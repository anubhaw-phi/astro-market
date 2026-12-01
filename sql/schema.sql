-- Portable ANSI SQL DDL (compatible with DuckDB and PostgreSQL)
-- Astro-Market Research Engine: Daily Feature Store

-- 1. Long Format: Every planet for every snapshot
CREATE TABLE IF NOT EXISTS planet_daily (
    snapshot_id VARCHAR(64) NOT NULL,
    snapshot_type VARCHAR(32) NOT NULL,
    datetime_utc TIMESTAMP NOT NULL,
    planet VARCHAR(16) NOT NULL,
    tropical_lon DOUBLE PRECISION NOT NULL,
    ayanamsa_value DOUBLE PRECISION NOT NULL,
    sidereal_lon DOUBLE PRECISION NOT NULL,
    rashi INTEGER NOT NULL,
    degree DOUBLE PRECISION NOT NULL,
    nakshatra INTEGER NOT NULL,
    pada INTEGER NOT NULL,
    speed DOUBLE PRECISION NOT NULL,
    is_retrograde BOOLEAN NOT NULL,
    is_combust BOOLEAN NOT NULL,
    is_vargottama BOOLEAN NOT NULL,
    declination DOUBLE PRECISION NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    sun_elongation DOUBLE PRECISION NOT NULL,
    moon_illumination DOUBLE PRECISION NOT NULL,
    rashi_lord VARCHAR(16) NOT NULL,
    nakshatra_lord VARCHAR(16) NOT NULL,
    house_from_lagna_nse INTEGER NOT NULL,
    house_from_moon_nse INTEGER NOT NULL,
    house_from_lagna_bse INTEGER NOT NULL,
    house_from_moon_bse INTEGER NOT NULL,
    house_from_lagna_ind INTEGER NOT NULL,
    house_from_moon_ind INTEGER NOT NULL,
    ayanamsa_id VARCHAR(32) NOT NULL,
    ephemeris_mode VARCHAR(16) NOT NULL,
    PRIMARY KEY (snapshot_id, planet)
);

-- 2. Wide Format: Flattened row per snapshot with all 9 planets for instant filtering
CREATE TABLE IF NOT EXISTS astro_wide (
    snapshot_id VARCHAR(64) PRIMARY KEY,
    snapshot_type VARCHAR(32) NOT NULL,
    datetime_utc TIMESTAMP NOT NULL,
    -- Panchanga
    tithi INTEGER NOT NULL,
    tithi_fraction DOUBLE PRECISION NOT NULL,
    yoga INTEGER NOT NULL,
    karana INTEGER NOT NULL,
    vara INTEGER NOT NULL,
    -- Sun
    sun_rashi INTEGER NOT NULL,
    sun_nakshatra INTEGER NOT NULL,
    sun_pada INTEGER NOT NULL,
    sun_degree DOUBLE PRECISION NOT NULL,
    sun_speed DOUBLE PRECISION NOT NULL,
    sun_retrograde BOOLEAN NOT NULL,
    sun_combust BOOLEAN NOT NULL,
    sun_vargottama BOOLEAN NOT NULL,
    -- Moon
    moon_rashi INTEGER NOT NULL,
    moon_nakshatra INTEGER NOT NULL,
    moon_pada INTEGER NOT NULL,
    moon_degree DOUBLE PRECISION NOT NULL,
    moon_speed DOUBLE PRECISION NOT NULL,
    moon_retrograde BOOLEAN NOT NULL,
    moon_combust BOOLEAN NOT NULL,
    moon_vargottama BOOLEAN NOT NULL,
    -- Mars
    mars_rashi INTEGER NOT NULL,
    mars_nakshatra INTEGER NOT NULL,
    mars_pada INTEGER NOT NULL,
    mars_degree DOUBLE PRECISION NOT NULL,
    mars_speed DOUBLE PRECISION NOT NULL,
    mars_retrograde BOOLEAN NOT NULL,
    mars_combust BOOLEAN NOT NULL,
    mars_vargottama BOOLEAN NOT NULL,
    -- Mercury
    mercury_rashi INTEGER NOT NULL,
    mercury_nakshatra INTEGER NOT NULL,
    mercury_pada INTEGER NOT NULL,
    mercury_degree DOUBLE PRECISION NOT NULL,
    mercury_speed DOUBLE PRECISION NOT NULL,
    mercury_retrograde BOOLEAN NOT NULL,
    mercury_combust BOOLEAN NOT NULL,
    mercury_vargottama BOOLEAN NOT NULL,
    -- Jupiter
    jupiter_rashi INTEGER NOT NULL,
    jupiter_nakshatra INTEGER NOT NULL,
    jupiter_pada INTEGER NOT NULL,
    jupiter_degree DOUBLE PRECISION NOT NULL,
    jupiter_speed DOUBLE PRECISION NOT NULL,
    jupiter_retrograde BOOLEAN NOT NULL,
    jupiter_combust BOOLEAN NOT NULL,
    jupiter_vargottama BOOLEAN NOT NULL,
    -- Venus
    venus_rashi INTEGER NOT NULL,
    venus_nakshatra INTEGER NOT NULL,
    venus_pada INTEGER NOT NULL,
    venus_degree DOUBLE PRECISION NOT NULL,
    venus_speed DOUBLE PRECISION NOT NULL,
    venus_retrograde BOOLEAN NOT NULL,
    venus_combust BOOLEAN NOT NULL,
    venus_vargottama BOOLEAN NOT NULL,
    -- Saturn
    saturn_rashi INTEGER NOT NULL,
    saturn_nakshatra INTEGER NOT NULL,
    saturn_pada INTEGER NOT NULL,
    saturn_degree DOUBLE PRECISION NOT NULL,
    saturn_speed DOUBLE PRECISION NOT NULL,
    saturn_retrograde BOOLEAN NOT NULL,
    saturn_combust BOOLEAN NOT NULL,
    saturn_vargottama BOOLEAN NOT NULL,
    -- Rahu
    rahu_rashi INTEGER NOT NULL,
    rahu_nakshatra INTEGER NOT NULL,
    rahu_pada INTEGER NOT NULL,
    rahu_degree DOUBLE PRECISION NOT NULL,
    rahu_speed DOUBLE PRECISION NOT NULL,
    rahu_retrograde BOOLEAN NOT NULL,
    rahu_combust BOOLEAN NOT NULL,
    rahu_vargottama BOOLEAN NOT NULL,
    -- Ketu
    ketu_rashi INTEGER NOT NULL,
    ketu_nakshatra INTEGER NOT NULL,
    ketu_pada INTEGER NOT NULL,
    ketu_degree DOUBLE PRECISION NOT NULL,
    ketu_speed DOUBLE PRECISION NOT NULL,
    ketu_retrograde BOOLEAN NOT NULL,
    ketu_combust BOOLEAN NOT NULL,
    ketu_vargottama BOOLEAN NOT NULL,
    -- Reference Charts Active Vimshottari Dashas
    nse_running_mahadasha VARCHAR(16) NOT NULL,
    nse_running_antardasha VARCHAR(16) NOT NULL,
    bse_running_mahadasha VARCHAR(16) NOT NULL,
    bse_running_antardasha VARCHAR(16) NOT NULL,
    ind_running_mahadasha VARCHAR(16) NOT NULL,
    ind_running_antardasha VARCHAR(16) NOT NULL
);

-- 3. Planet Pairs: All 36 Unique Planet Pairs per Snapshot
CREATE TABLE IF NOT EXISTS planet_pairs (
    snapshot_id VARCHAR(64) NOT NULL,
    datetime_utc TIMESTAMP NOT NULL,
    planet1 VARCHAR(16) NOT NULL,
    planet2 VARCHAR(16) NOT NULL,
    angular_separation DOUBLE PRECISION NOT NULL,
    same_rashi BOOLEAN NOT NULL,
    same_nakshatra BOOLEAN NOT NULL,
    house_distance INTEGER NOT NULL,
    aspect_type_sign VARCHAR(32) NOT NULL,
    aspect_type_degree VARCHAR(32) NOT NULL,
    is_applying BOOLEAN NOT NULL,
    PRIMARY KEY (snapshot_id, planet1, planet2)
);

-- 4. Rashi Occupancy View
-- Supports queries like "SELECT * FROM rashi_occupancy WHERE rashi = 4 AND planet_list LIKE '%moon%'"
CREATE OR REPLACE VIEW rashi_occupancy AS
SELECT
    snapshot_id,
    datetime_utc,
    rashi,
    COUNT(planet) AS planet_count,
    STRING_AGG(planet, ', ' ORDER BY planet) AS planet_list
FROM planet_daily
GROUP BY snapshot_id, datetime_utc, rashi;
