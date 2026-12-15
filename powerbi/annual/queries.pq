// Create each query separately; LoadCsv uses RootFolder as in the supplied function.
// DimSupplier
Table.TransformColumnTypes(LoadCsv("DimSupplier.csv"),{{"supplier_key",Int64.Type},{"supplier",type text}})
// DimCategory
Table.TransformColumnTypes(LoadCsv("DimCategory.csv"),{{"category_key",Int64.Type},{"category",type text}})
// DimDate
Table.TransformColumnTypes(LoadCsv("DimDate.csv"),{{"date_key",Int64.Type},{"date",type date},{"year",Int64.Type},{"quarter",Int64.Type},{"month",type text}},"en-GB")
// FactTransaction
Table.TransformColumnTypes(LoadCsv("FactTransaction.csv"),{{"supplier_key",Int64.Type},{"category_key",Int64.Type},{"date_key",Int64.Type},{"amount_minor",Int64.Type},{"amount_gbp",type number},{"invalid",type logical}},"en-GB")
// FactException
Table.TransformColumnTypes(LoadCsv("FactException.csv"),{{"supplier_key",Int64.Type},{"category_key",Int64.Type},{"date_key",Int64.Type},{"score",Int64.Type}},"en-GB")
// DimTest
Table.TransformColumnTypes(LoadCsv("DimTest.csv"),{{"exceptions",Int64.Type}})
// FactMonth
Table.TransformColumnTypes(LoadCsv("FactMonth.csv"),{{"rows",Int64.Type},{"signed_minor",Int64.Type},{"positive_minor",Int64.Type},{"credit_minor",Int64.Type},{"positive_change_pct",type number},{"signed_ytd_minor",Int64.Type}},"en-GB")
// FactPeriodException
Table.TransformColumnTypes(LoadCsv("FactPeriodException.csv"),{{"rows",Int64.Type},{"positive_change_pct",type number}},"en-GB")
// FactReconciliation
Table.TransformColumnTypes(LoadCsv("FactReconciliation.csv"),{{"bank_minor",Int64.Type},{"gl_minor",Int64.Type},{"difference_minor",Int64.Type}})
// PopulationControls
Table.TransformColumnTypes(LoadCsv("PopulationControls.csv"),{{"source",Int64.Type},{"processed",Int64.Type},{"difference",Int64.Type}})
// FactAnnual
Table.TransformColumnTypes(LoadCsv("FactAnnual.csv"),{{"fiscal_year",type text},{"rows",Int64.Type},{"signed_minor",Int64.Type},{"positive_minor",Int64.Type},{"credit_minor",Int64.Type},{"signed_yoy_pct",type number}},"en-GB")
// FactAnnualSupplier
Table.TransformColumnTypes(LoadCsv("FactAnnualSupplier.csv"),{{"fiscal_year",type text},{"positive_minor",Int64.Type},{"lines",Int64.Type},{"share",type number}},"en-GB")
// RepeatedReferences
Table.TransformColumnTypes(LoadCsv("RepeatedReferences.csv"),{{"source_line",Int64.Type},{"amount_minor",Int64.Type},{"reference_group_rows",Int64.Type}},"en-GB")
