"""Проверка чтения сменного файла CRM и охвата заказов. Запускается expert-probes.mjs."""
from contextlib import chdir, redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile

import pandas as pd


def totals(orders, mask):
    return [int(mask.sum()), int(orders.loc[mask, "amount"].sum())]


def summarize(raw, orders, shops, clean_clients):
    clients = clean_clients(raw)
    assert clients["client_id"].notna().all() and clients["client_id"].is_unique
    assert orders["order_id"].notna().all() and orders["order_id"].is_unique
    assert shops["shop_id"].notna().all() and shops["shop_id"].is_unique

    card = orders["client_id"].str.strip().str.upper()
    has_card = card.notna() & card.ne("")
    known_card = has_card & card.isin(clients["client_id"])
    orphan = has_card & ~known_card
    no_card = ~has_card
    assert (known_card.astype(int) + orphan.astype(int) + no_card.astype(int)).eq(1).all()

    home = card.map(clients.set_index("client_id")["city"])
    shop = orders["shop_id"].map(shops.set_index("shop_id")["city"])
    covers_city = home.notna() & shop.notna()
    same_city = covers_city & home.eq(shop)
    active = card[known_card].nunique()
    total = [len(orders), int(orders["amount"].sum())]
    covered = totals(orders, covers_city)
    excluded = totals(orders, ~covers_city)
    by_card = {
        "зарегистрированная карта": totals(orders, known_card),
        "без анкеты": totals(orders, orphan),
        "без карты": totals(orders, no_card),
    }
    assert [sum(counts) for counts in zip(*by_card.values())] == total
    assert [sum(counts) for counts in zip(covered, excluded)] == total
    return clients, {
        "журнал": {"вход": len(raw), "полные копии": len(raw) - len(raw.drop_duplicates()),
                    "прежние версии": len(raw.drop_duplicates()) - len(clients), "выход": len(clients)},
        "карт с заказами": active,
        "доля активных": round(100 * active / len(clients), 1),
        "разных карт без анкеты": card[orphan].nunique(),
        "итог, заказы и ₽": total,
        "по статусу карты, заказы и ₽": by_card,
        "сравнимы города, заказы и ₽": covered,
        "несравнимы города, заказы и ₽": excluded,
        "совпадают города, заказы и ₽": totals(orders, same_city),
        "доля сопоставимых заказов": round(100 * covered[0] / total[0], 1),
        "доля выручки сопоставимых заказов": round(100 * covered[1] / total[1], 1),
        "свой город, % сопоставимых заказов": round(100 * same_city.sum() / covered[0], 1),
    }


def load_from_template(path, filename, template):
    code = [cell["source"] for cell in template["cells"] if cell["cell_type"] == "code"]
    first = "".join(code[0]).replace(
        'CLIENTS_FILE = "clients_raw.csv"', f'CLIENTS_FILE = "{filename}"'
    )
    assert f'CLIENTS_FILE = "{filename}"' in first
    loaded = {}
    with chdir(path), redirect_stdout(StringIO()):
        exec(first, loaded)
        exec("".join(code[1]), loaded)
    return loaded["raw"], loaded["orders"], loaded["shops"]


def check_project(clean_clients, report, template, pipeline_example):
    source_dir = Path("/home/pyodide")
    names = ["clients_raw.csv", "orders_3m.csv", "shops.csv"]
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp)
        data = path / "data"
        data.mkdir()
        for name in names:
            (data / name).write_bytes((source_dir / name).read_bytes())
        raw, orders, shops = load_from_template(path, names[0], template)
        clients, base = summarize(raw, orders, shops, clean_clients)
        assert base["журнал"] == {"вход": 307, "полные копии": 8, "прежние версии": 6, "выход": 293}
        assert base["карт с заказами"] == 260 and base["доля активных"] == 88.7
        assert base["по статусу карты, заказы и ₽"] == {
            "зарегистрированная карта": [1247, 427950],
            "без анкеты": [0, 0],
            "без карты": [842, 282245],
        }
        assert base["сравнимы города, заказы и ₽"][0] == 1183
        assert base["совпадают города, заказы и ₽"][0] == 1007

        key = raw["client_id"].str.strip().str.upper()
        active_id, removed_id = "C1000", "C1001"
        assert set([active_id, removed_id]) <= set(orders["client_id"].dropna())
        latest = (raw[key.eq(active_id)].sort_values("signup_date").tail(1)
                  .assign(client_id=" c1000 ", city="Пермь", source="от друзей", signup_date="2026-11-30"))
        assert raw.loc[key.eq(active_id), "signup_date"].lt(latest["signup_date"].iloc[0]).all()
        extra = latest.assign(client_id="C-PROBE-NO-ORDERS")
        replacement = pd.concat([raw, latest, extra, extra], ignore_index=True)
        replacement.to_csv(data / "crm_next.csv", index=False)

        next_raw, same_orders, same_shops = load_from_template(path, "crm_next.csv", template)
        next_clients, next_summary = summarize(next_raw, same_orders, same_shops, clean_clients)
        assert next_summary["журнал"] == {"вход": 310, "полные копии": 9, "прежние версии": 7, "выход": 294}
        next_card = next_clients.set_index("client_id").loc[active_id]
        assert next_card["city"] == "Пермь" and next_card["source"] == "друзья"
        assert next_summary["карт с заказами"] == 260 and next_summary["доля активных"] == 88.4
        assert next_summary["по статусу карты, заказы и ₽"] == base["по статусу карты, заказы и ₽"]
        assert next_summary["совпадают города, заказы и ₽"] != base["совпадают города, заказы и ₽"]

        without_card = replacement[~replacement["client_id"].str.strip().str.upper().eq(removed_id)]
        without_card.to_csv(data / "crm_orphan.csv", index=False)
        orphan_raw, same_orders, same_shops = load_from_template(path, "crm_orphan.csv", template)
        _, orphan_summary = summarize(orphan_raw, same_orders, same_shops, clean_clients)
        lost = totals(orders, orders["client_id"].eq(removed_id))
        assert orphan_summary["по статусу карты, заказы и ₽"]["без анкеты"] == lost
        assert orphan_summary["разных карт без анкеты"] == 1
        assert orphan_summary["карт с заказами"] == 259
        assert orphan_summary["итог, заказы и ₽"] == base["итог, заказы и ₽"]

        runs = {}
        for name, run_raw, part in (
            ("вся осень", raw, orders),
            ("только ноябрь", raw, orders[orders["datetime"].dt.month.eq(11)]),
            ("другая CRM", next_raw, orders),
            ("другая CRM с заказами без анкеты", orphan_raw, orders),
        ):
            results = report(run_raw, part)
            runs[name] = results
        assert runs["вся осень"]["active_pct"] == 88.7 and runs["только ноябрь"]["active_pct"] == 73.0
        assert runs["другая CRM"]["active_pct"] == 88.4 and runs["другая CRM"]["clients"] == 294
        assert runs["другая CRM с заказами без анкеты"]["active_pct"] == orphan_summary["доля активных"]
        assert runs["другая CRM"]["avg_revenue_active"] == runs["вся осень"]["avg_revenue_active"]

        earlier = pd.to_datetime(raw["signup_date"]).groupby(key).min()
        before_registration = orders["datetime"].dt.normalize().lt(orders["client_id"].map(earlier))
        assert totals(orders, before_registration) == [30, 11168]
        assert orders.loc[before_registration, "client_id"].nunique() == 10

        def narrative(summary):
            total = summary["итог, заказы и ₽"][0]
            eligible = summary["сравнимы города, заказы и ₽"][0]
            matched = summary["совпадают города, заказы и ₽"][0]
            cards = summary["журнал"]["выход"]
            active = summary["карт с заказами"]
            active_pct = summary["доля активных"]
            return (f"Заказы были у {active} из {cards} карт ({active_pct}%). "
                    f"Оба города известны для {eligible} из {total} заказов, совпали у {matched}.")

        repeat = {}
        for name, table in (("DataFrame", clients),
                            ("после повторного чтения CSV", pd.read_csv(StringIO(clients.to_csv(index=False)),
                                                                       dtype={"phone": "string"}))):
            try:
                second = clean_clients(table)
                pd.testing.assert_frame_equal(
                    clients.set_index("client_id").sort_index(),
                    second.set_index("client_id").sort_index(),
                    check_dtype=False,
                )
            except Exception as error:
                repeat[name] = f"{type(error).__name__}: {str(error).splitlines()[0]}"
            else:
                repeat[name] = "ключи и значения совпадают"

        conflict = pd.concat([latest.assign(city="Москва"), latest.assign(city="Пермь")], ignore_index=True)
        tied = {}
        try:
            tied["прямой порядок"] = clean_clients(conflict)["city"].tolist()
            tied["обратный порядок"] = clean_clients(conflict.iloc[::-1])["city"].tolist()
        except (ValueError, AssertionError) as error:
            tied["результат"] = f"{type(error).__name__}: {error}"
        incomplete = data / "crm_missing_date.csv"
        raw.drop(columns=["signup_date"]).to_csv(incomplete, index=False)
        incomplete_example = pipeline_example.replace(
            '"clients_raw.csv"', '"crm_missing_date.csv"'
        )
        with chdir(data), redirect_stdout(StringIO()):
            try:
                exec(incomplete_example, {})
            except (ValueError, KeyError, AssertionError) as error:
                missing_column = f"{type(error).__name__}: {error}"
            else:
                missing_column = "файл без signup_date обработан"

        return {
            "исходная CRM": base,
            "новая версия анкеты и карта без заказов": next_summary,
            "удалили из CRM одну активную карту": orphan_summary,
            "report": runs,
            "срок до регистрации, заказы и ₽": totals(orders, before_registration),
            "текст исходного вывода": narrative(base),
            "текст нового вывода": narrative(next_summary),
            "повторная очистка": repeat,
            "конфликт даты версии": tied,
            "нет обязательной колонки": missing_column,
        }
