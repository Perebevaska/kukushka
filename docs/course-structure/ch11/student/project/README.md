# Очередь проверки рукописных цифр

Комплект строит очередь для одного пакета и позволяет повторить прогноз сохранённой MLP без обучения. Блокнот показывает сравнение моделей и оценку очереди после открытия меток. Письмо содержит результаты для пилота.

## Среда

Расчёт проверен на Python 3.12.14, numpy 2.4.6, pandas 3.0.6, scikit-learn 1.8.0, scipy 1.18.1, joblib 1.6.0 и matplotlib 3.10.9.

```sh
python -m pip install numpy==2.4.6 pandas==3.0.6 scikit-learn==1.8.0 scipy==1.18.1 joblib==1.6.0 matplotlib==3.10.9 jupyterlab
```

Запускайте команды из этой папки. Для результатов обучения откройте project.ipynb в Jupyter и выполните ячейки сверху вниз в чистом ядре. Для оценки фиксированной партии начните с первых двух этапов блокнота в указанном порядке.

## Вход и выход

CSV batch.csv содержит 450 строк. Целая неотрицательная position — постоянное место в исходной партии. Уникальный image_id — строка с ведущими нулями. Далее идут p0…p63, начиная с левого верхнего пикселя по строкам слева направо, в диапазоне от 0 до 16. Скрипт делит их на 16. Колонки прочитываются по именам.

В predictions.csv и queue.csv поля position,image_id,prediction,confidence. Прогноз — целая цифра 0–9, уверенность — максимум вероятностей десяти классов от 0 до 1. Полный прогноз упорядочен по position. Очередь отсортирована по возрастанию confidence, при равенстве по исходной position. Для другого лимита берётся до указанного числа строк в этом же порядке.

## Контроль поставки

Запустите команду, направляя новые результаты во временную папку, и сравните их с сохранёнными.

```sh
check_dir="$(mktemp -d)"
python review_digits.py --model model.joblib --input batch.csv --limit 37 --predictions "$check_dir/predictions.csv" --queue "$check_dir/queue.csv"
cmp predictions.csv "$check_dir/predictions.csv"
cmp queue.csv "$check_dir/queue.csv"
```

Для второй проверки перемешайте строки, сохраняя исходные ключи, и установите меньший лимит.

```sh
python - "$check_dir" <<'PY'
from pathlib import Path
import sys
import pandas as pd

folder = Path(sys.argv[1])
batch = pd.read_csv("batch.csv", dtype={"image_id": str})
batch.sample(frac=1, random_state=8).to_csv(folder / "shuffled.csv", index=False)
PY
python review_digits.py --model model.joblib --input "$check_dir/shuffled.csv" --limit 7 --predictions "$check_dir/shuffled_predictions.csv" --queue "$check_dir/queue7.csv"
cmp predictions.csv "$check_dir/shuffled_predictions.csv"
head -n 8 queue.csv > "$check_dir/expected7.csv"
cmp "$check_dir/expected7.csv" "$check_dir/queue7.csv"
```

Нулевой код всех трёх сравнений означает, что исходная партия и переставленная дали те же 450 прогнозов, а очередь из 7 строк совпала с началом очереди из 37.
