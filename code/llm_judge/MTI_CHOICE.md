# Why i2b2 was chosen as the single MTI model

Measured on the same 400 English turns (Sakhi 200, MTS-Dialog 200), all six Stanza models:

| MTI model | entities | unique terms | turns with >=1 entity | tags | tags with >=20 examples |
|---|---|---|---|---|---|
| i2b2 | 527 | 388 | 51% (Sakhi 64%, MTS 38%) | 3 | 3 |
| bionlp13cg | 300 | 120 | 33% (47%, 18%) | 9 | 5 |
| bc5cdr | 246 | 106 | 28% (37%, 19%) | 2 | 2 |
| radiology | 213 | 122 | 26% (30%, 20%) | 5 | 3 |
| anatem | 151 | 69 | 21% (28%, 13%) | 1 | 1 |
| ncbi_disease | 116 | 63 | 18% (26%, 8%) | 1 | 1 |

Reasons: (1) largest coverage - 1.75x the next model, in both datasets, so MT systems are compared on the most terms; (2) its three tags (PROBLEM, TREATMENT, TEST) are clinical categories of the kind patients and doctors discuss, and all three have >=20 examples, so "which medical information is problematic" can be answered per tag; (3) trained on clinical notes, closest in register to doctor-patient text; (4) the other models' tags are mostly either too narrow (one tag: anatem, ncbi_disease) or too sparse/biological (bionlp13cg: 4 of 9 tags have <20 examples).
Not chosen because of accuracy: in the earlier Bengali judging, i2b2's strict approval (62.5%) was below ncbi_disease (71.9%) and bc5cdr (70.3%), which are narrow and easy. That is why the final run uses a rubric judge on i2b2 spans, and the MTI step is error-analysed separately (en_span_ok).
