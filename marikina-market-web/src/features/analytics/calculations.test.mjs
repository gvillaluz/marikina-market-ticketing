import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import test from "node:test";
import vm from "node:vm";
import { randomUUID } from "node:crypto";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import ts from "typescript";

const require = createRequire(import.meta.url);
const { QueryClient, QueryClientProvider } = require("@tanstack/react-query");
const root = path.resolve(
  path.dirname(new URL(import.meta.url).pathname.replace(/^\/(\w:)/, "$1")),
  "../..",
);
function load(relative, overrides = {}, cache = new Map()) {
  const file = path.resolve(root, relative);
  if (cache.has(file)) return cache.get(file);
  const module = { exports: {} };
  cache.set(file, module.exports);
  const code = ts.transpileModule(fs.readFileSync(file, "utf8"), {
    compilerOptions: {
      module: ts.ModuleKind.CommonJS,
      target: ts.ScriptTarget.ES2022,
      jsx: ts.JsxEmit.ReactJSX,
      esModuleInterop: true,
    },
  }).outputText;
  vm.runInNewContext(
    code,
    {
      module,
      exports: module.exports,
      Error,
      Date,
      crypto: { randomUUID },
      require(id) {
        if (id in overrides) return { __esModule: true, ...overrides[id] };
        if (id.endsWith(".css"))
          return {
            __esModule: true,
            default: new Proxy({}, { get: (_, key) => key }),
          };
        if (id.endsWith(".webp"))
          return { __esModule: true, default: "fixture.webp" };
        if (!id.startsWith(".") && !id.startsWith("@/")) return require(id);
        const base = id.startsWith("@/")
          ? path.resolve(root, id.slice(2))
          : path.resolve(path.dirname(file), id);
        const resolved = [
          base,
          `${base}.ts`,
          `${base}.tsx`,
          `${base}/index.ts`,
          `${base}/index.tsx`,
        ].find((p) => fs.existsSync(p) && fs.statSync(p).isFile());
        assert.ok(resolved, `Cannot resolve ${id}`);
        const alias = `@/${path
          .relative(root, resolved)
          .replaceAll("\\", "/")
          .replace(/\.tsx?$/, "")}`;
        if (alias in overrides)
          return { __esModule: true, ...overrides[alias] };
        return load(path.relative(root, resolved), overrides, cache);
      },
    },
    { filename: file },
  );
  return module.exports;
}

const state = {
  isLoading: false,
  isError: false,
  errorMessage: "Unavailable",
  onRetry() {},
};

test("one labelled year control describes the selected full Manila year for all analytics", () => {
  const Page = load("features/analytics/pages/AdminAnalyticsPage.tsx", {
    "@/api/client": { default: {} },
  }).default;
  const html = renderToStaticMarkup(
    React.createElement(
      QueryClientProvider,
      { client: new QueryClient() },
      React.createElement(
        MemoryRouter,
        { initialEntries: ["/analytics?year=2025"] },
        React.createElement(Page),
      ),
    ),
  );
  assert.match(html, /<label[^>]*for="analytics-year"[^>]*>Year<\/label>/);
  assert.match(html, /id="analytics-year"[^>]*value="2025"/);
  assert.match(html, /January–December 2025/);
});
function render(name, props) {
  const Component = load(`features/analytics/components/${name}.tsx`).default;
  return renderToStaticMarkup(
    React.createElement(Component, { ...state, ...props }),
  );
}

test("category counts identify category matches rather than unique tickets and zero data has a neutral chart", () => {
  const html = render("ViolationTypeDistribution", {
    data: [
      { category: "Sanitation", ticketCount: 2, percentage: 66.7 },
      { category: "Licensing", ticketCount: 2, percentage: 66.7 },
    ],
  });
  assert.match(html, /<strong>4<\/strong>\s*<span>Category matches<\/span>/);
  assert.match(html, /ticket can have multiple categories/i);
  assert.match(html, /50%/); // The donut's shares are of the four category matches.
  const empty = render("ViolationTypeDistribution", {
    data: [{ category: "Sanitation", ticketCount: 0, percentage: 0 }],
  });
  assert.match(empty, /conic-gradient\(#e8edf3 0% 100%\)/);
});

test("resolution card does not label late-resolved tickets as remaining cases", () => {
  const html = render("ResolutionRateCard", {
    data: { ticketCount: 3, resolvedWithinSevenDays: 1, resolutionRate: 33.3 },
  });
  assert.match(html, /Other tickets/);
  assert.doesNotMatch(html, /Remaining/);
  assert.match(html, /<strong>2<\/strong>/);
});

test("analytics panels show loading during a retry even when cached data exists", () => {
  const { useAdminAnalyticsPage } = load(
    "features/analytics/hooks/useAdminAnalyticsPage.ts",
    {
      "@/api/client": { default: {} },
      "@tanstack/react-query": {
        useQuery: () => ({
          data: [],
          isLoading: false,
          isFetching: true,
          isError: true,
          refetch() {},
        }),
      },
    },
  );
  function Probe() {
    const { yearControl, ...panels } = useAdminAnalyticsPage();
    assert.ok(yearControl.year > 0);
    assert.ok(Object.values(panels).every((panel) => panel.isLoading));
    return null;
  }
  renderToStaticMarkup(
    React.createElement(MemoryRouter, null, React.createElement(Probe)),
  );
});

test("every analytics query sends the selected year and separates years in its cache key", async () => {
  const queries = [];
  const requests = [];
  const { useAdminAnalyticsPage } = load(
    "features/analytics/hooks/useAdminAnalyticsPage.ts",
    {
      "@/api/client": {
        default: {
          get: async (route, options) => {
            requests.push({ route, year: options.params.year });
            return { data: [] };
          },
        },
      },
      "@tanstack/react-query": {
        useQuery: (options) => {
          queries.push(options);
          return {
            data: [],
            isLoading: false,
            isFetching: false,
            isError: false,
            refetch() {},
          };
        },
      },
    },
  );
  function Probe() {
    useAdminAnalyticsPage();
    return null;
  }
  for (const year of [2025, 2024]) {
    renderToStaticMarkup(
      React.createElement(
        MemoryRouter,
        { initialEntries: [`/analytics?year=${year}`] },
        React.createElement(Probe),
      ),
    );
  }
  assert.equal(queries.length, 16);
  for (let i = 0; i < queries.length; i++) {
    assert.equal(queries[i].queryKey[2], i < 8 ? 2025 : 2024);
    await queries[i].queryFn();
  }
  assert.equal(
    new Set(queries.map((query) => JSON.stringify(query.queryKey))).size,
    16,
  );
  assert.equal(new Set(requests.map((request) => request.route)).size, 8);
  assert.deepEqual(
    requests.map((request) => request.year),
    [...Array(8).fill(2025), ...Array(8).fill(2024)],
  );
});

test("market sections and hotspots show warnings and tickets apart, not one inspection count", () => {
  const sections = render("MarketSectionAggregationChart", {
    data: [
      { marketSectionId: 3, marketSectionName: "Meat", warningCount: 0, ticketCount: 1, totalInspectionCount: 1 },
      { marketSectionId: 2, marketSectionName: "Produce", warningCount: 2, ticketCount: 3, totalInspectionCount: 5 },
    ],
  });
  assert.match(sections, /2 warnings · 3 tickets/);
  assert.match(sections, /0 warnings · 1 ticket(?!s)/);
  assert.doesNotMatch(sections, /inspection/i);
  const hotspots = render("HotspotRankingTable", {
    data: [
      {
        rank: 1, marketSectionId: 2, marketSectionName: "Produce", warningCount: 2, ticketCount: 3,
        totalInspectionCount: 5, previousPeriodCount: 0, trend: "Rising",
      },
    ],
  });
  assert.match(hotspots, /<th[^>]*>Warnings<\/th><th[^>]*>Tickets<\/th>/);
  assert.match(hotspots, /<td>Produce<\/td><td>2<\/td><td>3<\/td>/);
  assert.doesNotMatch(hotspots, /<th[^>]*>Count<\/th>|inspection/i);
});

test("the ratio card says warnings and tickets instead of inspections", () => {
  const html = render("InspectionRatioCard", {
    data: { warningCount: 2, ticketCount: 4, totalInspectionCount: 6, warningPercentage: 33.3, ticketPercentage: 66.7 },
  });
  assert.match(html, /6 warnings and tickets in total/);
  assert.doesNotMatch(html, /inspection/i);
});

test("the time chart says it counts tickets only", () => {
  assert.match(render("PeakViolationHeatmap", { data: [] }), /Tickets only; warnings are not included\./);
});

test("the trend chart draws a tickets line and a warnings line per month", () => {
  const html = render("ViolationTrendChart", {
    data: [{ year: 2026, month: 1, monthName: "Jan", ticketCount: 4, warningCount: 2 }],
  });
  assert.match(html, /Tickets and Warnings Over Time/);
  assert.match(html, /Monthly counts of tickets and warnings issued\./);
  assert.doesNotMatch(html, /Tickets only|Level/);
  const legend = [...html.matchAll(/<i aria-hidden="true"><\/i>([^<]+)<\/span>/g)].map((match) => match[1]);
  assert.deepEqual(legend, ["Tickets", "Warnings"]);
  // Grid top is 4, so the steps are 4, 3, 2, 1, 0. January's 4 tickets sit at y 142 - 4/4 * 130 = 12; its 2 warnings at 142 - 2/4 * 130 = 77.
  assert.deepEqual([...html.matchAll(/text-anchor="end"[^>]*>(\d+)</g)].map((match) => match[1]), ["4", "3", "2", "1", "0"]);
  assert.match(html, /<g class="series tickets"><polyline points="38,12 /);
  assert.match(html, /<g class="series warnings"><polyline points="38,77 /);
});

test("the trend chart skips a line with nothing all year and keeps its year picker", () => {
  const html = render("ViolationTrendChart", {
    data: [
      { year: 2025, month: 3, monthName: "Mar", ticketCount: 1, warningCount: 1 },
      { year: 2026, month: 1, monthName: "Jan", ticketCount: 4, warningCount: 0 },
    ],
  });
  // The newest year shows first; 2026 has no warnings, so only the tickets line is drawn.
  assert.match(html, /<span>2026 · January–December<\/span>/);
  assert.deepEqual([...html.matchAll(/<option[^>]*>(\d+)<\/option>/g)].map((match) => match[1]), ["2026", "2025"]);
  assert.equal([...html.matchAll(/<polyline/g)].length, 1);
  assert.match(html, /<g class="series tickets">/);
});

test("the risk ranking has no Severity Level column", () => {
  const html = render("VendorRiskRankingTable", {
    data: [{ rank: 1, businessName: "Synthetic Shop", businessAccountNumber: "BA-0001", offenseCount: 2, riskScore: 60 }],
  });
  const headers = [...html.matchAll(/<th scope="col">([^<]+)<\/th>/g)].map((match) => match[1]);
  assert.deepEqual(headers, ["Rank", "Business Name", "Business Account Number", "Offense Count", "Risk Score"]);
  assert.match(html, /<td>2<\/td><td><span class="riskScore mediumRisk">Moderate Risk · 60<\/span><\/td>/);
  assert.match(html, /Offenses are for the selected year\. Risk scores and ranking use current compliance\./);
  assert.doesNotMatch(html, /Severity|Level/);
  const empty = render("VendorRiskRankingTable", { data: [] });
  assert.match(empty, /colSpan="5"|colspan="5"/);
});
