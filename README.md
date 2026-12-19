# RADecoy
**LIGHT & FAST Decoy Generator Theoretically Based on Protein Torsion Angles**
`RADecoy` is a lightweight, high-throughput protein conformational decoy generator built on pure NumPy and Biotite.
Designed for machine learning data augmentation and structural benchmarking.
it generates biophysically plausible decoys without heavy molecular dynamics (MD) or force-field overhead.
# RADmetrics
Benchmarking protein structural evaluation metrics, only backbone atoms & alphacarbon (**RMSD**, **lDDT**, **TM-score**)

- **Author**: Mu Jin Kim (B.S. student @ Kyungpook National University, Department of Biotechnology)
- **Contact**: radishj24@gmail.com
- **Git Strategy**: Managed under GitFlow branching model

---

## Environment & Dependencies

| Tool / Library | Version |
| :--- | :--- |
| **Python** | `3.11` |
| **Biotite** | `1.6.0` |
| **NumPy** | `1.26.4` |
| **PyTorch** | `2.13.0` |
| **Pandas** | `3.0.5` |

---

## Directory Structure

```text
RADmetrics/
├── radmetrics/  
│   ├── decoy/  
│   │   ├── __init__.py
│   │   └── preparing.py 
│   ├── io/  
│   │   ├── __init__.py
│   │   ├── bash2py.py
│   │   └── parsing.py    
│   ├── metrics/   
│   │   ├── __init__.py
│   │   └── eval.py 
│   ├── __init__.py 
│   └── pipeline.py      
├── raw_dataset/       
├── result/    
├── scripts
│   └── gathering.sh
├── .gitattributes      
├── .gitignore
├── LICENSE
├── main.py                # 실행 파일
├── pixi.lock
├── pixi.toml
└── README.md
```

## Overview

### Pipeline Logic

1. **데이터 전처리 (정답 데이터셋 만들기)**
   1. Bash 이용 Protein Dataset 수집
   2. Python 이용 Data Parsing

2. **테스트 데이터셋 만들기**
   1. `AtomArray` torch 이용 텐서화
   2. 정답 데이터에 특정 강도 노이즈 주입
   3. 테스트 데이터로 저장

3. **결과 정리하기**
   1. 정답 데이터 및 테스트 데이터 로드
   2. TM-score, lDDT, RMSD 산출
   3. 결과 요약 출력 (`.csv`)

### Target Proteins

* **Standard Rigid Target**: `1CRN` (Crambin)
* **Domain-Flexible Target**: `1CLL` (Calmodulin)
* **Antibody**: `5DK3` (Pembrolizumab Fab)

---

### Potential Improvements

1. **Physical Decoy Set 구축**: Ramachandran plot 및 B-factor를 도입하여 물리·화학적으로 타당한 Decoy 생성을 구현.
2. **All-Atom 표현 복원**: 연산량 최적화 수행 후, 오픈소스를 활용하여 NSAA를 가장 가까운 Parental Standard Amino Acid로 근사(Approximation)하여 All-Atom 모델링 도전.
3. **Structure Selection 도입**: Target protein의 생체 내 구조적 특성을 반영하여 실제 형성 가능한 구조 위주로 선별하는 Structure Selection 프로세스를 구축. Decoy의 다양성, 규모, Physical/Chemical 타당성을 동시에 확보 가능.
