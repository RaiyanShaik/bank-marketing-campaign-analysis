# Raw data

Raw files live in `data/raw/`, which git ignores.

```bash
mkdir -p data/raw && cd data/raw
curl -fL -o bank_marketing.zip "https://archive.ics.uci.edu/static/public/222/bank+marketing.zip"
unzip bank_marketing.zip -d outer
unzip outer/bank-additional.zip -d additional
```

| File | SHA-256 |
|---|---|
| `bank_marketing.zip` | `e0bf5f5de5b846e2f18e9d90606637267d46dfa260e0f17bb12e605db5efbeb4` |
| `additional/bank-additional/bank-additional-full.csv` | `74adfc578bf77a7ff4bb1ba4a9f8709d9e3c6907342959c2c8416847e0afb4d8` |
