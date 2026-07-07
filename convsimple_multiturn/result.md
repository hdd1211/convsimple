### Evaluation Results（gpt-4o）

| Strategy         | Pass\@1 | Recall | MRR    |
| ---------------- | ------- | ------ | ------ |
| baseline         | 35.25%  | 56.50% | 0.4376 |
| code\_only       | 35.25%  | 46.50% | 0.3792 |
| dynamic\_pruning | 35.25%  | 75.25% | 0.4925 |

### Evaluation Results(cs1-deepseek-v4-flash)

| Strategy         | Pass\@1 | Recall  | MRR    |
| ---------------- | ------- | ------- | ------ |
| baseline         | 87.88%  | 99.39%  | 0.9310 |
| code\_only       | 87.88%  | 93.33%  | 0.9032 |
| dynamic\_pruning | 87.88%  | 100.00% | 0.9336 |

### Evaluation Results(cs1-qwen3.5:4b)

| Strategy         | Pass\@1 | Recall | MRR    |
| :--------------- | :------ | :----- | :----- |
| baseline         | 29.70%  | 52.73% | 0.3730 |
| code\_only       | 29.70%  | 58.18% | 0.3849 |
| dynamic\_pruning | 29.70%  | 55.15% | 0.3769 |

