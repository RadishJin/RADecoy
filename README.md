# RADecoy
**LIGHT & FAST Decoy Generator Based on Protein Torsion Angles**
  
`RADecoy` is a lightweight protein conformational decoy generator.  
Designed for machine learning data augmentation and structural benchmarking.  
It generates decoys without heavy molecular dynamics (MD) or force-field overhead.
  
- **Author**: Mu Jin Kim (B.S. student @ Kyungpook National University, Department of Biotechnology)
- **Contact**: radishj24@gmail.com
> Successor to [RADmetrics]

## Test Sample Proteins & Results (Basic Noise = 0.02Å)

| **1. Standard Rigid Target**<br>Crambin (`1CRN`) | **2. Domain-Flexible Target**<br>Calmodulin (`1CLL`) | **3. Large Antibody**<br>Pembrolizumab (`5DK3`) |
| :---: | :---: | :---: |
| <img width="260" alt="1CRN_SUM" src="https://github.com/user-attachments/assets/94c65b04-7373-47be-9998-4d29567abd8f" /> | <img width="260" alt="1CLL_SUM" src="https://github.com/user-attachments/assets/35d13842-7bba-4e47-b6ff-9048772b75bf" /> | <img width="260" alt="5DK3_SUM" src="https://github.com/user-attachments/assets/97a9f268-d9c6-4061-b926-e075bcf2d1c7" /> |
| `GT = 1°` · `LT = 15°~30°`<br>`Cutoff = 2.0Å` | `GT = 1°` · `LT = 15°~30°`<br>`Cutoff = 2.0Å` | `LT = 10°~20°`<br>`Cutoff = 2.0Å` |


## Key Features
- Zero-Overhead Pure Python Stack
- Biophysical Guardrails
  - Peptide Planarity Lock
  - Rigid-Body Sidechain Synchronization
  - Steric Clash Rejection
- Two Available Perturbation Modes:
  - Global subtle Torsion (GT mode)
  - Local extreme Torsion (LT mode)

## Environment & Dependencies

| Tool / Library | Version |
| :--- | :--- |
| **Python** | `3.12+` |
| **Biotite** | `2.0.0` |
| **NumPy** | `2.5.5` |
| **Pandas** | `3.1.2` |

## Architecture & Pipeline
```mermaid
flowchart TD
    A["User Inputs: PDB ID, σ, Mode (GT/LT)"] --> B["RCSB PDB (.cif.gz)"]
    B --> C["Backbone Thermal Noise (σ)"]
    C --> D["Segment-Aware Torsion Rotation"]
    
    subgraph Guardrails ["Biophysical Guardrails"]
        direction LR
        G1["Peptide Planarity Lock (ω)"]
        G2["Rigid-Body Sidechain Sync"]
    end
    
    D -.-> Guardrails
    D --> E["Steric Clash Filter"]
    E -->|Pass| F["Output: Decoy (.cif.gz) + Metrics"]
    E -->|Reject| D
```
