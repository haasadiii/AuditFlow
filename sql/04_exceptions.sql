SELECT f.finding_id,f.test_id,f.severity,t.source_line,t.amount_gbp,t.supplier FROM exceptions f JOIN transactions t ON f.transaction_id=t.transaction_id ORDER BY f.finding_id;
