"""Создать только обучение и запрос без ответов. Аргумент — новый каталог."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

out = Path(sys.argv[1])
out.mkdir()
data = load_digits()
training, holdout = train_test_split(np.arange(len(data.data)), test_size=0.25,
                                    random_state=42, stratify=data.target)
for name, indices in [('train', training), ('batch', holdout)]:
    frame = pd.DataFrame(data.data[indices].astype(int), columns=[f'p{i}' for i in range(64)])
    frame.insert(0, 'image_id', [f'{i:04d}' for i in indices])
    if name == 'train':
        frame['label'] = data.target[indices]
    else:
        frame.insert(0, 'position', np.arange(len(indices)))
    frame.to_csv(out / f'{name}.csv', index=False)
