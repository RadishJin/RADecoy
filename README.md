# RADecoy
**LIGHT & FAST Decoy Generator Based on Protein Torsion Angles**
  
`RADecoy` is a lightweight protein conformational decoy generator.  
Designed for machine learning data augmentation and structural benchmarking.  
It generates decoys without heavy molecular dynamics (MD) or force-field overhead.
  
- **Author**: Mu Jin Kim (B.S. student @ Kyungpook National University, Department of Biotechnology)
- **Contact**: radishj24@gmail.com
> Successor to [RADmetrics]
___
### Test Sample Proteins & Results (Basic Noise = 0.02Å)
1. **Standard Rigid Target**: Crambin - `1CRN` (GT = 1°, LT = 15°~30°, Cutoff = 2.0Å)
<img width="400" height="305" alt="1CRN_OG-2" src="https://github.com/user-attachments/assets/2f0783cf-e2f2-4909-aef3-4bb25de91aba" /> <img width="400" height="305" alt="1CRN_GT-2" src="https://github.com/user-attachments/assets/11ccb772-4de5-4e43-921e-1015c3931cd1" />

<img width="400" height="305" alt="1CRN_LT-2" src="https://github.com/user-attachments/assets/4b96197f-7332-4856-ab06-c82718d8cf37" />
<img width="400" height="305" alt="1CRN_SUM-2" src="https://github.com/user-attachments/assets/79b2ebe9-d4d6-49ea-a1e1-e602768b3d54" />
3. **Domain-Flexible Target**: Calmodulin - `1CLL` (GT = 1°, LT = 15°~30°, Cutoff = 2.0Å)

4. **Antibody**: Pembrolizumab Fab - `5DK3` (GT = 1°, LT = 15°~30°, Cutoff = 2.0Å)


---
=======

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
