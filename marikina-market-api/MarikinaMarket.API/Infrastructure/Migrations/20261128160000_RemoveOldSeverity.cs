using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace MarikinaMarket.API.Infrastructure.Migrations
{
    /// <summary>
    /// Removes the old Minor/Moderate/High severity (ADR 0001, #170): the ordinance's severity, the ticket's
    /// highest severity and the offence rule's old copy. The Severity Level replaces them. Down brings the
    /// columns back empty; the old values are not kept.
    /// </summary>
    public partial class RemoveOldSeverity : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropColumn(name: "severity", table: "ordinances");
            migrationBuilder.DropColumn(name: "highest_severity", table: "tickets");
            migrationBuilder.DropColumn(name: "severity", table: "ordinance_penalty_tiers");
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.AddColumn<string>(name: "severity", table: "ordinance_penalty_tiers", type: "text", nullable: true);
            migrationBuilder.AddColumn<string>(name: "highest_severity", table: "tickets", type: "text", nullable: true);
            migrationBuilder.AddColumn<string>(name: "severity", table: "ordinances", type: "text", nullable: true);
        }
    }
}
