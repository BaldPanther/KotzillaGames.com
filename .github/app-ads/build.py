"""Собирает app-ads.txt сайта: общий файл CAS + наши индивидуальные строки.

Общий файл CAS берётся с https://cas.ai/app-ads.txt (в нём есть все сети, включая Gadsme,
которого нет в сводном файле на GitHub CAS). Наши строки лежат рядом в own.txt.

Запуск: python .github/app-ads/build.py  (из любой папки)
Если CAS отдал что-то подозрительное, скрипт падает и app-ads.txt не трогает.
"""
import pathlib
import sys
import urllib.request

SOURCE = "https://cas.ai/app-ads.txt"
HERE = pathlib.Path(__file__).resolve().parent
OWN = HERE / "own.txt"
OUT = HERE.parents[1] / "app-ads.txt"
OWN_HEADER = "#=== Kotzilla Games (platform.cas.ai)"
MIN_RECORDS = 3000      # в общем файле CAS сейчас ~7000 записей
MIN_SHARE = 0.7         # новый общий файл не меньше 70 % записей от того, что на сайте


def records(text):
    """Строки-записи: без комментариев и переменных вида OwnerDomain=..."""
    out = []
    for line in text.splitlines():
        body = line.split("#", 1)[0].strip()
        if body and "," in body:
            out.append(line.strip())
    return out


def key(line):
    """Ключ для сравнения: домен, ID, тип связи — без пробелов и регистра."""
    body = line.split("#", 1)[0]
    parts = [p.strip().lower() for p in body.split(",")]
    return tuple(parts[:3])


def fetch():
    req = urllib.request.Request(SOURCE, headers={"User-Agent": "Mozilla/5.0 (app-ads sync)"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")


def main():
    base = fetch()
    base_records = records(base)

    if "ownerdomain=cas.ai" not in base.lower():
        sys.exit("Ошибка: в файле CAS нет строки OwnerDomain=cas.ai — похоже, пришла не та страница")
    if len(base_records) < MIN_RECORDS:
        sys.exit(f"Ошибка: в файле CAS всего {len(base_records)} записей (ожидается от {MIN_RECORDS})")
    if OUT.exists():
        current = len(records(OUT.read_text(encoding="utf-8")))
        if len(base_records) < current * MIN_SHARE:
            sys.exit(f"Ошибка: в файле CAS {len(base_records)} записей, на сайте {current} — слишком резкое падение")

    base_keys = {key(r) for r in base_records}
    own = records(OWN.read_text(encoding="utf-8"))
    added = [r for r in own if key(r) not in base_keys]
    skipped = [r for r in own if key(r) in base_keys]

    result = base.rstrip("\n") + "\n"
    if added:
        result += OWN_HEADER + "\n" + "\n".join(added) + "\n"

    OUT.write_text(result, encoding="utf-8", newline="\n")

    first_line = base.split("\n", 1)[0]
    print(f"{first_line} | записей CAS: {len(base_records)} | наших дописано: {len(added)}")
    for r in skipped:
        print(f"  уже есть в общем файле, пропущено: {r}")


if __name__ == "__main__":
    main()
