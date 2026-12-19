using MarikinaMarket.API.Domain.Entities;
using MarikinaMarket.API.Infrastructure.Persistence;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Migrations;
using Microsoft.EntityFrameworkCore.Migrations.Operations;
using Xunit;

namespace MarikinaMarket.Tests;

public class OrdinancePenaltyMigrationTests
{
    [Fact]
    public void Model_has_no_old_severity_on_ordinances_offence_rules_or_tickets()
    {
        using var context = Context();
        Assert.False(context.Database.HasPendingModelChanges());
        var ordinance = context.Model.FindEntityType(typeof(Ordinance))!;
        Assert.Null(ordinance.FindProperty("Severity"));
        var tier = context.Model.FindEntityType(typeof(OrdinancePenaltyTier))!;
        Assert.Null(tier.FindProperty("Severity"));
        Assert.Null(tier.FindProperty("LegacySeverity"));
        Assert.Null(context.Model.FindEntityType(typeof(Ticket))!.FindProperty("HighestSeverity"));
        Assert.Null(context.Model.FindEntityType(typeof(Ticket))!.FindProperty("SeverityLevel"));
        Assert.Null(tier.FindProperty("AdditionalPenalty"));
        Assert.True(tier.FindProperty("PenaltyAmount")!.IsNullable);
        Assert.Equal(1000, tier.FindProperty("PenaltyTerms")!.GetMaxLength());
    }

    [Fact]
    public void Migration_preserves_catalog_ids_fines_and_old_severity_without_touching_ticket_history()
    {
        using var context = Context();
        var assembly = context.GetService<IMigrationsAssembly>();
        var entry = assembly.Migrations.Single(pair => pair.Key == "20261031112520_OrdinancePenaltyRules");
        var migration = assembly.CreateMigration(entry.Value, context.Database.ProviderName!);
        Assert.DoesNotContain(migration.UpOperations, operation => operation is DropColumnOperation or DeleteDataOperation or DropTableOperation);
        foreach (var operation in migration.UpOperations)
        {
            if (operation.GetType().GetProperty("Table")?.GetValue(operation) is string table)
                Assert.Contains(table, new[] { "ordinances", "ordinance_penalty_tiers" });
        }
        var sql = context.GetService<IMigrator>().GenerateScript("20261030163743_OrdinanceSectionAndSpecificCategory", entry.Key);
        foreach (var table in new[] { "tickets", "ticket_violations", "businesses", "persons", "ticket_evidences", "community_service_logs" })
            Assert.DoesNotContain(table, sql);
        Assert.Contains("SET severity = first_tier.severity", sql);
        Assert.Contains("fine_kind = 'Fixed'", sql);
        Assert.Contains("legacy.offense_number = 0", sql);
        Assert.Contains("explicit_first.offense_number = 1", sql);
        Assert.DoesNotContain("SET penalty_amount", sql);
        Assert.DoesNotContain("DELETE FROM", sql);
        var rollback = Assert.IsType<SqlOperation>(migration.DownOperations.First()).Sql;
        Assert.Contains("Rollback blocked", rollback);
        Assert.Contains("severity IS NULL", rollback);
        Assert.Contains("fine_kind <> 'Fixed'", rollback);
        Assert.Contains("IS DISTINCT FROM", rollback);
    }

    [Fact]
    public void Removing_the_old_severity_drops_exactly_its_three_columns()
    {
        using var context = Context();
        var assembly = context.GetService<IMigrationsAssembly>();
        var entry = assembly.Migrations.Single(pair => pair.Key == "20261128160000_RemoveOldSeverity");
        var migration = assembly.CreateMigration(entry.Value, context.Database.ProviderName!);
        var dropped = migration.UpOperations.Select(operation => Assert.IsType<DropColumnOperation>(operation))
            .Select(operation => $"{operation.Table}.{operation.Name}").Order();
        Assert.Equal(["ordinance_penalty_tiers.severity", "ordinances.severity", "tickets.highest_severity"], dropped);
    }

    [Fact]
    public void Removing_the_Severity_Level_drops_its_two_columns_and_marks_every_score_due()
    {
        using var context = Context();
        var assembly = context.GetService<IMigrationsAssembly>();
        var entry = assembly.Migrations.Single(pair => pair.Key == "20261219090000_RemoveSeverityLevel");
        var migration = assembly.CreateMigration(entry.Value, context.Database.ProviderName!);
        var dropped = migration.UpOperations.OfType<DropColumnOperation>()
            .Select(operation => $"{operation.Table}.{operation.Name}").Order();
        Assert.Equal(["ordinance_penalty_tiers.additional_penalty", "tickets.severity_level"], dropped);
        var markDue = Assert.Single(migration.UpOperations.OfType<SqlOperation>()).Sql;
        Assert.Equal("UPDATE businesses SET score_updated_at = TIMESTAMPTZ '2000-01-01 00:00:00+00';", markDue);
        Assert.Equal(3, migration.UpOperations.Count);
    }

    private static AppDbContext Context() => new(new DbContextOptionsBuilder<AppDbContext>()
        .UseNpgsql("Host=localhost;Database=unused;Username=unused").UseSnakeCaseNamingConvention().Options);
}
