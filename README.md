# every-model

Every car ever built. One repo.

A complete global automobile engineering archive — every make, model, propulsion system, schematic, and specification from the carriage to now. Aggregates NHTSA, EPA, USPTO, Euro NCAP, and 15+ data sources into a single searchable database.

## Install

```bash
pip install -e .
```

## Usage

```bash
# List all known data sources
python -m every_model sources
python -m every_model sources --access free

# Harvest vehicle data from NHTSA (2020-2026)
python -m every_model harvest --start 1990 --end 2026

# Search the database
python -m every_model search "Tesla"
python -m every_model search "V8" --limit 100

# Statistics
python -m every_model stats
```

## Data Sources (15+ built-in)

Free APIs: NHTSA (complaints, recalls, VIN decode), EPA fuel economy, Wikidata, OpenStreetMap. Patent databases: USPTO, European Patent Office. Safety ratings: Euro NCAP, IIHS. Historical: Henry Ford Museum archive, automobile-catalog.com (75,000+ models).

## Why

If you want to build the next car, you need to understand every car that came before it. Down to tire choice reasoning.

## License

MIT
