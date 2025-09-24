# Roof Results Tool (with requirements)

This package includes a Python script `run_roof_analysis.py` that:
- Reads EPW weather files for Warszawa, Kraków, Gdańsk from `climate_data/`.
- Computes annual and monthly energy savings between standard and cool roof.
- Produces a results CSV and a PNG chart, and bundles them into a results_package.zip.

## Installation
Create a virtual environment (recommended) and install requirements:

```bash
pip install -r requirements.txt
```

## Usage
1. Create a folder `climate_data/` and put in the files:
   - POL_Warsaw.epw
   - POL_Krakow.epw
   - POL_Gdansk.epw

   You can download EPW files from Climate.OneBuilding.org or EnergyPlus.net.

2. Run the script:

```bash
python run_roof_analysis.py
```

3. Results will appear in `results_out/`.
