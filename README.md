# RADecoy
**LIGHT & FAST Decoy Generator Based on Protein Torsion Angles**  

<img width="946" height="570" alt="Screenshot 2026-12-21 at 4 57 02 PM" src="https://github.com/user-attachments/assets/80473aad-2b64-49b6-9a01-a056a1bd5410" />

**[Download Latest Release (Windows / macOS)](https://github.com/RadishJin/RADecoy/releases)**  
*You can use this sample for test (1CLL) [1CLL.cif.gz](blob:https://github.com/7b64052c-7670-464b-9326-0e756830b81a)*

`RADecoy` is a lightweight protein conformational decoy generator.  
Designed for machine learning data augmentation and structural benchmarking.  
It generates decoys without heavy molecular dynamics (MD) or force-field overhead.
  
- **Author**: Mu Jin Kim (B.S. student @ Kyungpook National University, Department of Biotechnology)
- **Contact**: radishj24@gmail.com
> Successor to RADmetrics


## Test Proteins & Results (±1.3 RMSD, ±0.85 lDDT, ~3s per 100 decoys)
| **1. Standard Rigid Target**<br>Crambin (`1CRN`) | **2. Domain-Flexible Target**<br>Calmodulin (`1CLL`) | **3. Large Antibody**<br>Pembrolizumab (`5DK3`) |
| :---: | :---: | :---: |
|<img width="400" height="305" alt="1CRN_SUM-2" src="https://github.com/user-attachments/assets/e9f96820-570f-4597-873e-06d727dfd05d" /> | <img width="400" height="305" alt="1CLL_SUM-2" src="https://github.com/user-attachments/assets/d0aa383f-017c-409d-aea4-d3bf9ee6d1c8" /> | <img width="400" height="305" alt="5DK3_SUM-2" src="https://github.com/user-attachments/assets/acc6359e-84ed-4b00-a16f-624fc54c468e" /> |
| `GT = 1°` · `LT = 15°~30°`<br>`Cutoff = 2.0Å` | `GT = 1°` · `LT = 15°~30°`<br>`Cutoff = 2.0Å` | `LT = 10°~20°` *(LT only)*<br>`Cutoff = 2.0Å` |
| 🟢 Native · 🟠 GT · 🟣 LT | 🟢 Native · 🟠 GT · 🟣 LT | ⚪ Native · 🎨 LT *(Colored)* |

## Custom Variables
 * **Basic Noise(IMMUTABLE = 0.02Å)** : Erases floating-point coordinate fingerprints and imitates thermal perturbation.
 * **GT sigma(default = 1°)** : Standard deviation of Gaussian torsion angle perturbation applied globally across the backbone.
 * **LT Range of Degree(default = 15°~30°)** : Total cumulative torsion angle shifts applied locally at the selective hinge site.
 * **Cutoff(default = 2.0Å)** : Minimal allowed inter-atomic distance between non-bonded heavy atoms.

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
