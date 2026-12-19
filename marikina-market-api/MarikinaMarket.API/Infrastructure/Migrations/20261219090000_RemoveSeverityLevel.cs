using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace MarikinaMarket.API.Infrastructure.Migrations
{
    /// <summary>
    /// Removes the Severity Level (#183, #184; supersedes ADR 0001): the ticket's saved level and the offence rule's
    /// Additional Penalty. Every business's score is marked due, so the server's next score update recalculates all of
    /// them with the new weights. Down brings the columns back with default values; the removed values are not kept.
    /// </summary>
    public partial class RemoveSeverityLevel : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropColumn(name: "severity_level", table: "tickets");
            migrationBuilder.DropColumn(name: "additional_penalty", table: "ordinance_penalty_tiers");
            migrationBuilder.Sql("UPDATE businesses SET score_updated_at = TIMESTAMPTZ '2000-01-01 00:00:00+00';");
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.AddColumn<string>(name: "additional_penalty", table: "ordinance_penalty_tiers", type: "text", nullable: false, defaultValue: "None");
            migrationBuilder.AddColumn<int>(name: "severity_level", table: "tickets", type: "integer", nullable: true);
        }
    }
}
