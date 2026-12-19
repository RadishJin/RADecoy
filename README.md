# RADecoy
**LIGHT & FAST Decoy Generator Based on Protein Torsion Angles**
  
`RADecoy` is a lightweight protein conformational decoy generator.
Designed for machine learning data augmentation and structural benchmarking.  
It generates decoys without heavy molecular dynamics (MD) or force-field overhead.  
  
- **Author**: Mu Jin Kim (B.S. student @ Kyungpook National University, Department of Biotechnology)
- **Contact**: radishj24@gmail.com
- **Git Strategy**: Managed under GitFlow branching model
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

- User Inputs : Prot ID(PDB), σ(Basic Noise), ...
- RCSB PDB (.cif.gz)
- Backbone Thermal Noise(σ)
- Segment-Aware Torsion Rotation (Global or Local)
- Steric Clash Filter
- Compressed mmCIF (.cif.gz) + 


### Test Sample Proteins & Results

* **Standard Rigid Target**: `1CRN` (Crambin)
* **Domain-Flexible Target**: `1CLL` (Calmodulin)
* **Antibody**: `5DK3` (Pembrolizumab Fab)