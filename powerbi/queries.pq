// Create each named query separately. RootFolder is a text parameter.
// FactTransaction
let S=LoadCsv("FactTransaction"), T=Table.TransformColumnTypes(S,{{"transaction_id",type text},{"supplier_key",Int64.Type},{"date_key",Int64.Type},{"category_key",Int64.Type},{"amount_gbp",Currency.Type},{"amount_minor",Int64.Type},{"invalid",type logical}},"en-GB") in T
// FactException
let S=LoadCsv("FactException"), T=Table.TransformColumnTypes(S,{{"transaction_id",type text},{"supplier_key",Int64.Type},{"date_key",Int64.Type},{"category_key",Int64.Type},{"score",Int64.Type},{"amount_gbp",Currency.Type}},"en-GB") in T
// DimSupplier
Table.TransformColumnTypes(LoadCsv("DimSupplier"),{{"supplier_key",Int64.Type}})
// DimDate
Table.TransformColumnTypes(LoadCsv("DimDate"),{{"date_key",Int64.Type},{"date",type date}},"en-GB")
// DimCategory
Table.TransformColumnTypes(LoadCsv("DimCategory"),{{"category_key",Int64.Type}})
// DimTest
Table.TransformColumnTypes(LoadCsv("DimTest"),{{"exceptions",Int64.Type}})
// FactReconciliation
Table.TransformColumnTypes(LoadCsv("FactReconciliation"),{{"bank_minor",Int64.Type},{"gl_minor",Int64.Type},{"difference_minor",Int64.Type}})
