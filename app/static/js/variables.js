/**
 * OCEANIA — Centralized Ocean Variable Definitions
 * Categorized scientific definitions for physical, biogeochemical & in-situ observation variables.
 */

const SCIENTIFIC_CATEGORIES = {
    'ocean': {
        id: 'ocean',
        label: 'OCEAN',
        icon: '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M2 12c3-3 7-3 10 0s7 3 10 0M2 17c3-3 7-3 10 0s7 3 10 0"/></svg>'
    },
    'biology': {
        id: 'biology',
        label: 'BIOLOGY',
        icon: '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 2a9 9 0 0 1 9 9c0 5-4 9-9 9s-9-4-9-9a9 9 0 0 1 9-9z"/><path d="M12 7v10M8 11l4-4 4 4"/></svg>'
    },
    'atmosphere': {
        id: 'atmosphere',
        label: 'ATMOSPHERE',
        icon: '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 14h14a3 3 0 1 0-3-3M3 18h18a2 2 0 1 0-2-2"/></svg>'
    },
    'cryosphere': {
        id: 'cryosphere',
        label: 'CRYOSPHERE',
        icon: '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 2v20M2 12h20M5 5l14 14M19 5L5 19"/></svg>'
    },
    'observations': {
        id: 'observations',
        label: 'OBSERVATIONS',
        icon: '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="3"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4"/></svg>'
    }
};

const OCEAN_VARIABLES = {
    // === 1. OCEAN CATEGORY ===
    'temperature': {
        id: 'temperature',
        category: 'ocean',
        displayName: 'Sea Surface Temperature',
        shortName: 'Temperature',
        subtitle: 'OSTIA REANALYSIS',
        unit: '°C',
        sourceType: 'Copernicus Marine / Global Analysis',
        resolution: '~9 km (0.083°)',
        min: -2,
        max: 35,
        ticks: ['-2', '5', '15', '25', '35'],
        gradClass: 'temperature-grad',
        colorblindGradClass: 'colorblind-viridis-grad',
        depthSupport: [0, 50, 100, 200, 500, 1000, 2000, 4000],
        description: 'Kinetic thermal energy of the upper ocean layer, regulating marine habitats and air-sea heat fluxes.'
    },
    'temp_anomaly': {
        id: 'temp_anomaly',
        category: 'ocean',
        displayName: 'Sea Temperature Anomaly',
        shortName: 'Temp. anomaly',
        subtitle: 'CLIMATE INDICATOR',
        unit: '°C',
        sourceType: 'Copernicus Marine Climate Indicators',
        resolution: '~9 km (0.083°)',
        min: -4,
        max: 4,
        ticks: ['-4', '-2', '0', '+2', '+4'],
        gradClass: 'anomaly-grad',
        colorblindGradClass: 'colorblind-diverging-grad',
        depthSupport: [0, 50, 100, 200, 500],
        description: 'Deviation of ocean temperature from the long-term historical climatological baseline (1993–2022).'
    },
    'salinity': {
        id: 'salinity',
        category: 'ocean',
        displayName: 'Practical Salinity',
        shortName: 'Salinity',
        subtitle: 'PHYSICS 3D MODEL',
        unit: 'psu',
        sourceType: 'Copernicus Marine / Global Physics Analysis',
        resolution: '~9 km (0.083°)',
        min: 31,
        max: 39,
        ticks: ['31', '32.5', '35', '37.5', '39'],
        gradClass: 'salinity-grad',
        colorblindGradClass: 'colorblind-haline-grad',
        depthSupport: [0, 50, 100, 200, 500, 1000, 2000, 4000],
        description: 'Measurement of dissolved mineral salts in sea water, driving thermohaline global overturning circulation.'
    },
    'currents': {
        id: 'currents',
        category: 'ocean',
        displayName: 'Ocean Current Velocity',
        shortName: 'Currents',
        subtitle: '3D VELOCITY VECTORS',
        unit: 'm/s',
        sourceType: 'Copernicus Marine / Global Ocean Physics',
        resolution: '~9 km (0.083°)',
        min: 0,
        max: 2.5,
        ticks: ['0', '0.5', '1.0', '1.8', '2.5'],
        gradClass: 'currents-grad',
        colorblindGradClass: 'colorblind-mako-grad',
        depthSupport: [0, 50, 100, 200, 500, 1000, 2000],
        description: 'Horizontal speed and vector streamlines of surface and subsurface ocean water transport.'
    },
    'ssh': {
        id: 'ssh',
        category: 'ocean',
        displayName: 'Sea Surface Height Above Geoid',
        shortName: 'Sea surface height',
        subtitle: 'SATELLITE ALTIMETRY',
        unit: 'm',
        sourceType: 'Copernicus Marine / Multi-Mission Altimeter',
        resolution: '~14 km (0.125°)',
        min: -2,
        max: 1,
        ticks: ['-2', '-1', '0', '0.5', '1'],
        gradClass: 'ssh-grad',
        colorblindGradClass: 'colorblind-diverging-grad',
        depthSupport: [0],
        description: 'Dynamic ocean topography measuring ocean gyres, planetary waves, and geostrophic currents.'
    },
    'waves': {
        id: 'waves',
        category: 'ocean',
        displayName: 'Significant Wave Height',
        shortName: 'Wave height',
        subtitle: 'SPECTRAL WAM MODEL',
        unit: 'm',
        sourceType: 'Copernicus Marine / Global Wave Model',
        resolution: '~9 km (0.083°)',
        min: 0,
        max: 12,
        ticks: ['0', '2', '4', '8', '12'],
        gradClass: 'waves-grad',
        colorblindGradClass: 'colorblind-rocket-grad',
        depthSupport: [0],
        description: 'Average height of the highest one-third of waves in a wave spectrum generated by local and remote wind fields.'
    },

    // === 2. BIOLOGY CATEGORY ===
    'chlorophyll': {
        id: 'chlorophyll',
        category: 'biology',
        displayName: 'Chlorophyll-a Concentration',
        shortName: 'Chlorophyll-a',
        subtitle: 'OCEAN COLOUR BGC',
        unit: 'mg/m³',
        sourceType: 'Copernicus Marine / Ocean Colour Biogeochemistry',
        resolution: '~4 km (0.04°)',
        min: 0.01,
        max: 10,
        ticks: ['0.01', '0.1', '0.5', '2.0', '10'],
        gradClass: 'chlorophyll-grad',
        colorblindGradClass: 'colorblind-algae-grad',
        depthSupport: [0, 50, 100, 200],
        description: 'Photosynthetic pigment index quantifying phytoplankton biomass and marine primary biological productivity.'
    },
    'oxygen': {
        id: 'oxygen',
        category: 'biology',
        displayName: 'Dissolved Oxygen Concentration',
        shortName: 'Oxygen',
        subtitle: 'PISCES ECOSYSTEM',
        unit: 'mmol/m³',
        sourceType: 'Copernicus Marine / PISCES Biogeochemical Model',
        resolution: '~25 km (0.25°)',
        min: 0,
        max: 320,
        ticks: ['0', '60', '150', '240', '320'],
        gradClass: 'oxygen-grad',
        colorblindGradClass: 'colorblind-viridis-grad',
        depthSupport: [0, 100, 500, 1000, 2000, 4000],
        description: 'Concentration of gaseous O2 dissolved in sea water, identifying oxygen minimum zones (OMZs) and hypoxic waters.'
    },
    'acidity': {
        id: 'acidity',
        category: 'biology',
        displayName: 'Ocean Acidity (in-situ pH)',
        shortName: 'Acidity (pH)',
        subtitle: 'CARBON FLUX MODEL',
        unit: 'pH',
        sourceType: 'Copernicus Marine / Global BGC Reanalysis',
        resolution: '~25 km (0.25°)',
        min: 7.7,
        max: 8.4,
        ticks: ['7.7', '7.9', '8.1', '8.3', '8.4'],
        gradClass: 'acidity-grad',
        colorblindGradClass: 'colorblind-plasma-grad',
        depthSupport: [0, 100, 500, 1000, 2000, 4000],
        description: 'Negative logarithm of ocean hydrogen ion concentration, tracking ocean acidification from anthropogenic CO2 uptake.'
    },
    'biomass': {
        id: 'biomass',
        category: 'biology',
        displayName: 'Phytoplankton Biomass Carbon',
        shortName: 'Biomass',
        subtitle: 'PELAGIC ECOSYSTEM',
        unit: 'g C/m²',
        sourceType: 'Copernicus Marine / Pelagic Ecosystem Analysis',
        resolution: '~25 km (0.25°)',
        min: 0.1,
        max: 20,
        ticks: ['0.1', '1', '5', '12', '20'],
        gradClass: 'biomass-grad',
        colorblindGradClass: 'colorblind-rocket-grad',
        depthSupport: [0, 100, 200],
        description: 'Total carbon mass of photosynthetic microorganisms supporting the marine food web.'
    },

    // === 3. ATMOSPHERE CATEGORY ===
    'wind': {
        id: 'wind',
        category: 'atmosphere',
        displayName: '10m Surface Wind Speed',
        shortName: 'Wind',
        subtitle: 'ECMWF REANALYSIS',
        unit: 'm/s',
        sourceType: 'Copernicus Marine / Atmospheric Reanalysis',
        resolution: '~12 km (0.1°)',
        min: 0,
        max: 30,
        ticks: ['0', '6', '12', '20', '30'],
        gradClass: 'wind-grad',
        colorblindGradClass: 'colorblind-viridis-grad',
        depthSupport: [0],
        description: 'Magnitude of atmospheric wind vectors 10 meters above sea surface level.'
    },

    // === 4. CRYOSPHERE CATEGORY ===
    'sea_ice': {
        id: 'sea_ice',
        category: 'cryosphere',
        displayName: 'Sea Ice Concentration',
        shortName: 'Sea ice',
        subtitle: 'OSI-SAF SATELLITE',
        unit: '%',
        sourceType: 'Copernicus Marine / OSI-SAF',
        resolution: '~10 km',
        min: 0,
        max: 100,
        ticks: ['0', '25', '50', '75', '100'],
        gradClass: 'sea-ice-grad',
        colorblindGradClass: 'colorblind-cividis-grad',
        depthSupport: [0],
        description: 'Fraction of ocean surface covered by sea ice, critical for polar energy balance and navigational routing.'
    },

    // === 5. OBSERVATIONS CATEGORY ===
    'argo': {
        id: 'argo',
        category: 'observations',
        displayName: 'ARGO Autonomous Profiling Float Array',
        shortName: 'ARGO Floats',
        subtitle: 'GDAC IN-SITU',
        unit: 'Floats',
        sourceType: 'Euro-Argo ERIC / Global Data Assembly Centre (GDAC)',
        resolution: 'Point Profiles (0–2000m)',
        min: 0,
        max: 2000,
        ticks: ['0m', '500m', '1000m', '1500m', '2000m'],
        gradClass: 'argo-grad',
        colorblindGradClass: 'colorblind-argo-grad',
        depthSupport: [0, 50, 100, 200, 500, 1000, 2000],
        description: 'Global array of ~4,000 autonomous robotic floats measuring vertical temperature and salinity profiles down to 2,000m depth.'
    }
};

// Helper methods for accessing variable system
window.OceanVariables = {
    get(id) {
        if (!id) return OCEAN_VARIABLES['salinity'];
        const normalized = id.replace(/-/g, '_');
        return OCEAN_VARIABLES[normalized] || OCEAN_VARIABLES['salinity'];
    },
    getAll() {
        return Object.values(OCEAN_VARIABLES);
    },
    getByCategory(category) {
        return Object.values(OCEAN_VARIABLES).filter(v => v.category === category);
    },
    getCategories() {
        return Object.values(SCIENTIFIC_CATEGORIES);
    },
    getCategory(categoryId) {
        return SCIENTIFIC_CATEGORIES[categoryId];
    },
    getIds() {
        return Object.keys(OCEAN_VARIABLES);
    },
    supportsDepth(id, depth) {
        const v = this.get(id);
        return v && v.depthSupport && v.depthSupport.includes(Number(depth));
    }
};
