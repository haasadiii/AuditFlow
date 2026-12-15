// Create a text parameter RootFolder = absolute path to auditflow/powerbi/screening/data (no trailing slash).
// Create a blank query named LoadCsv, paste this function, disable load.
(fileName as text) as table =>
let
  Raw = Csv.Document(File.Contents(RootFolder & "/" & fileName), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
  Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true])
in Headers
