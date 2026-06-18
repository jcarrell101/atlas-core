CREATE TABLE IF NOT EXISTS assets (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    asset_type TEXT NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    source TEXT DEFAULT 'jarvis',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS asset_relationships (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    parent_asset_id UUID REFERENCES assets(id) ON DELETE CASCADE,
    child_asset_id UUID REFERENCES assets(id) ON DELETE CASCADE,
    relationship_type TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(parent_asset_id, child_asset_id, relationship_type)
);

CREATE TABLE IF NOT EXISTS file_assets (
    file_id UUID REFERENCES files(id) ON DELETE CASCADE,
    asset_id UUID REFERENCES assets(id) ON DELETE CASCADE,
    PRIMARY KEY(file_id, asset_id)
);

CREATE INDEX IF NOT EXISTS idx_assets_type ON assets(asset_type);
CREATE INDEX IF NOT EXISTS idx_assets_name ON assets(name);
CREATE INDEX IF NOT EXISTS idx_relationship_parent ON asset_relationships(parent_asset_id);
CREATE INDEX IF NOT EXISTS idx_relationship_child ON asset_relationships(child_asset_id);
