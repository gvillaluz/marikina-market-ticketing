using MarikinaMarket.API.Application.DTOs.Analytics.Response;
using MarikinaMarket.API.Application.DTOs.Ordinance.Response;
using MarikinaMarket.API.Application.DTOs.Tickets.Internal;
using MarikinaMarket.API.Application.DTOs.Tickets.Response;
using MarikinaMarket.API.Application.DTOs.Vendor.Response;
using MarikinaMarket.API.Domain.Entities;
using MarikinaMarket.API.Infrastructure.Persistence;
using MarikinaMarket.API.Infrastructure.Repositories;
using Microsoft.EntityFrameworkCore;
using Xunit;

namespace MarikinaMarket.Tests;

// The Severity Level and Additional Penalty are removed from the whole server (#183, #184).
public class SeverityLevelRemovedTests
{
    [Theory]
    [InlineData(typeof(AdminTicketSummaryResponse))]
    [InlineData(typeof(TicketDetailResponse))]
    [InlineData(typeof(InspectionSummaryResponse))]
    [InlineData(typeof(FineSummaryResponse))]
    [InlineData(typeof(OrdinanceFineBreakdownItem))]
    [InlineData(typeof(OrdinancePenaltyTierResponse))]
    [InlineData(typeof(VendorComplianceScoreResponse))]
    [InlineData(typeof(VendorRiskRankingResponse))]
    [InlineData(typeof(TicketAnalyticsResponse))]
    [InlineData(typeof(ViolationTrendPointResponse))]
    public void Reply_carries_no_level_or_additional_penalty(Type reply)
    {
        var names = reply.GetProperties().Select(property => property.Name);
        Assert.DoesNotContain(names, name =>
            name.Contains("Severity") || name.Contains("AdditionalPenalty") || name.Contains("LevelFourToFive")
            || (name.StartsWith("Level") && name.EndsWith("Count")));
    }

    [Fact]
    public async Task Every_business_is_due_for_a_new_score_after_the_database_change()
    {
        // The database change sets every score-updated time to 1 Jan 2000 (UTC), so the next score update takes all of them.
        var markedDue = new DateTime(2000, 1, 1, 0, 0, 0, DateTimeKind.Utc);
        var businesses = new List<Business>
        {
            new() { Id = 1, BusinessAccountNumber = "BA-0001", BusinessName = "Synthetic Shop A", QrCodeValue = "synthetic-1", ScoreUpdatedAt = markedDue },
            new() { Id = 2, BusinessAccountNumber = "BA-0002", BusinessName = "Synthetic Shop B", QrCodeValue = "synthetic-2", ScoreUpdatedAt = markedDue },
            new() { Id = 3, BusinessAccountNumber = "BA-0003", BusinessName = "Synthetic Shop C", QrCodeValue = "synthetic-3", ScoreUpdatedAt = markedDue }
        };
        await using var context = new AppDbContext(new DbContextOptionsBuilder<AppDbContext>().Options)
        {
            Businesses = new AccountDatabaseSet<Business>(businesses)
        };

        // Start of 19 Dec 2026 in Manila.
        var due = await new VendorRepository(context).GetBusinessesDueForScoreUpdateAsync(new DateTime(2026, 12, 18, 16, 0, 0, DateTimeKind.Utc));

        Assert.Equal([1, 2, 3], due.Select(business => business.Id));
    }
}
