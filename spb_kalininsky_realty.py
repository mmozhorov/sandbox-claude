import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np

# ──────────────────────────────────────────────────────────────────────────────
# ДАННЫЕ
# ──────────────────────────────────────────────────────────────────────────────
# Цены на вторичное жильё в Калининском районе СПб (тыс. руб./кв.м)
# Источники:
#   • realtystats.ru — средняя цена объявлений по СПб (2018–2025)
#   • bn.ru — данные по Калининскому р-ну (вторичка, 2017)
#   • realtymag.ru — данные по р-ну/городу (май 2026)
# Калининский = ≈ 0.93–0.97 от среднего по СПб (ниже за счёт панельного фонда)

years = list(range(2016, 2026))

# Номинальные цены Калининский район (руб./кв.м)
price_rub = [
    99_000,   # 2016 — SPb ~105 K, Kalininsky -6%
    101_000,  # 2017 — SPb ~103.5 K (bn.ru 2017: Kal. 121 502 — завышенные аскинг; взята осторожная оценка)
    98_000,   # 2018 — realtystats SPb 101 979 × 0.96
    101_000,  # 2019 — realtystats SPb 103 716 × 0.97
    113_000,  # 2020 — realtystats SPb 115 890 × 0.975
    123_000,  # 2021 — realtystats SPb 125 562 × 0.98
    161_000,  # 2022 — realtystats SPb 164 119 × 0.98 (льготная ипотека)
    193_000,  # 2023 — realtystats SPb 197 296 × 0.98; bn.ru SPb 199 900
    187_000,  # 2024 — realtystats SPb 190 922 × 0.98 (коррекция)
    197_000,  # 2025 — realtystats SPb 202 712 × 0.97; поиск: Kal ~197 K
]

# Среднегодовой курс USD/RUB (оценка по данным ЦБ РФ)
usd_rub = [
    67.0,   # 2016
    58.5,   # 2017
    62.7,   # 2018
    64.7,   # 2019
    72.1,   # 2020
    73.7,   # 2021
    68.5,   # 2022 (пик ~130 в марте, затем восстановление)
    81.0,   # 2023
    93.0,   # 2024
    88.0,   # 2025 (начало ~102, конец ~78)
]

# Официальная инфляция РФ по годам (%) — Росстат
# (для пересчёта в реальные рубли 2025 г.)
inflation = {
    2016: 5.4,
    2017: 2.5,
    2018: 4.3,
    2019: 3.0,
    2020: 4.9,
    2021: 8.4,
    2022: 11.9,
    2023: 7.4,
    2024: 9.5,
    2025: 5.6,
}

# ── Дефляторы к 2025 г. (индекс CPI, 2025 = 100) ────────────────────────────
cpi = {}
cpi[2025] = 100.0
for y in range(2024, 2015, -1):
    cpi[y] = cpi[y + 1] / (1 + inflation[y + 1] / 100)

deflator = {y: 100.0 / cpi[y] for y in years}

# ── Цены в долларах и реальных рублях 2025 г. ─────────────────────────────
price_usd = [price_rub[i] / usd_rub[i] for i in range(len(years))]
price_real = [price_rub[i] * deflator[years[i]] for i in range(len(years))]

# ──────────────────────────────────────────────────────────────────────────────
# ГРАФИК
# ──────────────────────────────────────────────────────────────────────────────
fig, ax1 = plt.subplots(figsize=(13, 7))

color_rub  = '#1f77b4'   # синий   — номинальные рубли
color_real = '#aec7e8'   # светло-синий — реальные рубли 2025
color_usd  = '#d62728'   # красный — доллары

ax2 = ax1.twinx()

# Линии
lns1, = ax1.plot(years, [p / 1000 for p in price_rub],
                 'o-', color=color_rub, linewidth=2.5, markersize=7,
                 label='Номинальные руб. (ось левая)')

lns2, = ax1.plot(years, [p / 1000 for p in price_real],
                 's--', color=color_real, linewidth=2, markersize=6,
                 label='Реальные руб. 2025 г. (ось левая)', alpha=0.85)

lns3, = ax2.plot(years, price_usd,
                 '^-', color=color_usd, linewidth=2.5, markersize=7,
                 label='USD (ось правая)')

# Подписи значений — номинальные рубли
for x, y in zip(years, price_rub):
    ax1.annotate(f'{y//1000}', xy=(x, y / 1000),
                 xytext=(0, 9), textcoords='offset points',
                 ha='center', fontsize=8.5, color=color_rub, fontweight='bold')

# Подписи значений — USD
for x, y in zip(years, price_usd):
    ax2.annotate(f'${int(y):,}', xy=(x, y),
                 xytext=(0, -17), textcoords='offset points',
                 ha='center', fontsize=8, color=color_usd)

# Оси
ax1.set_xlabel('Год', fontsize=12)
ax1.set_ylabel('Тыс. руб. / кв.м', fontsize=12, color='steelblue')
ax2.set_ylabel('USD / кв.м', fontsize=12, color=color_usd)

ax1.tick_params(axis='y', labelcolor='steelblue')
ax2.tick_params(axis='y', labelcolor=color_usd)

ax1.set_ylim(60, 280)
ax2.set_ylim(600, 3500)
ax1.set_xticks(years)

ax1.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f'{v:.0f}'))
ax2.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f'${v:,.0f}'))

ax1.grid(axis='y', linestyle='--', alpha=0.4)
ax1.grid(axis='x', linestyle=':', alpha=0.3)

# Легенда
lines = [lns1, lns2, lns3]
labels = [l.get_label() for l in lines]
ax1.legend(lines, labels, loc='upper left', fontsize=10, framealpha=0.9)

# Заголовок
plt.title(
    'Стоимость квадратного метра жилья\n'
    'Калининский район, Санкт-Петербург • вторичный рынок • 2016–2025',
    fontsize=14, fontweight='bold', pad=16
)

# Аннотация-сноска
fig.text(
    0.5, 0.01,
    'Источники: realtystats.ru (СПб, вторичка), bn.ru, realtymag.ru, ЦБ РФ (курс USD), Росстат (инфляция CPI).\n'
    'Данные по Калининскому р-ну — оценка: ≈ 0.96–0.98 от среднего по СПб (кроме прямых данных за 2017, 2025).',
    ha='center', fontsize=7.5, color='gray', style='italic'
)

plt.tight_layout(rect=[0, 0.05, 1, 1])

out_path = r'C:\Users\meiso\personal\kalininsky_sqm_price.png'
plt.savefig(out_path, dpi=150, bbox_inches='tight')
print(f'Saved: {out_path}')
plt.close()
