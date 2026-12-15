SELECT b.id AS bank_id,g.id AS gl_id,b.minor-g.minor AS difference_minor FROM bank b JOIN gl g ON b.reference=g.reference AND ABS(b.minor-g.minor)<=1 ORDER BY b.id,g.id;
