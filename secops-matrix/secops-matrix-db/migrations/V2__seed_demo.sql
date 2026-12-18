insert into findings (title, asset, likelihood, impact, risk_score) values
 ('Outdated OpenSSL on bastion', 'bastion-01', 'high',   'critical', 12),
 ('S3 bucket without encryption', 'logs-bucket', 'medium', 'high',     6),
 ('Weak password policy',         'idp',         'low',    'medium',   2);
