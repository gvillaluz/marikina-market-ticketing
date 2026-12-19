namespace MarikinaMarket.API.Application.DTOs.Analytics.Response
{
    public class ViolationTrendPointResponse
    {
        public int Year { get; set; }
        public int Month { get; set; }
        public required string MonthName { get; set; }
        public int TicketCount { get; set; }
        public int WarningCount { get; set; }
    }
}
