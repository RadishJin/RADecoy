# R A D e c o y
**LIGHT & FAST Decoy Generator Based on Protein Torsion Angles**
  
`RADecoy` is a lightweight protein conformational decoy generator.
Designed for machine learning data augmentation and structural benchmarking.  
It generates decoys without heavy molecular dynamics (MD) or force-field overhead.  
  
- **Author**: Mu Jin Kim (B.S. student @ Kyungpook National University, Department of Biotechnology)
- **Contact**: radishj24@gmail.com
> Successor to [RADmetrics]
---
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
| **Python** | `3.11+` |
| **Biotite** | `1.6.0` |
| **NumPy** | `1.26.4` |
| **Pandas** | `3.0.5` |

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
### Test Sample Proteins & Results

* **Standard Rigid Target**: `1CRN` (Crambin)
* **Domain-Flexible Target**: `1CLL` (Calmodulin)
* **Antibody**: `5DK3` (Pembrolizumab Fab)