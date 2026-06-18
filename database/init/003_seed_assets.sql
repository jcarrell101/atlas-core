INSERT INTO assets (asset_type, name, description)
VALUES
('organization', 'Blue Line Technology', 'IT services, MSP, low voltage, documentation'),
('organization', 'Blue Line Print and Design', 'Print shop, artwork, engineering plans, customer files'),
('personal_space', 'Justin Personal', 'Personal documents, family files, vehicles, house, projects')
ON CONFLICT DO NOTHING;
