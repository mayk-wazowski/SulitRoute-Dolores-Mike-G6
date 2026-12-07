# SulitRoute sample store data

**This is sample data for demos and testing. It is not live store data.**

SM Markets, Robinsons, Metro, Gaisano and Puregold do not offer a public API for
shelf prices (checked Dec 2026), so these files hold realistic sample prices instead.
Prices are set near the DTI suggested retail prices and typical Cebu market prices
for late 2026, with small differences per store. Store branches are real places in
Metro Cebu, but coordinates are approximate and the Puregold branch is a sample.

## Files

| File | What it holds |
| --- | --- |
| `products.json` | 40 grocery products (name, category, unit, size) |
| `stores/<store>.json` | One file per store: branch details and its price list |
| `routes.json` | Distance, travel time, jeepney fare and taxi fare between every pair of stores (one row covers both directions) |

A store file can leave a product out (the branch does not carry it) or mark it
`"in_stock": false`.

## Loading

```bash
python manage.py migrate
python manage.py load_sample_stores          # add or update
python manage.py load_sample_stores --clear  # wipe store data first, then load
```

On Render, run it once from the Shell tab after deploying, or add it to the build
command after `migrate`. Running it again updates rows instead of duplicating them.

## Adding a store

Copy one file in `stores/`, give it a new `slug`, change the branch details and
prices, add routes for it in `routes.json`, then run the command again.
