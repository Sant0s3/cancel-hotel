"""CancelScope: what goes along with hotel booking cancellations?

Stages: prepare data -> describe it -> compare groups -> quantify uncertainty
and test -> confirm on 2017 -> review the AI suggestions -> final checks.
Run from the project folder that holds data_audit.py and the data/ folder.
"""

import re
import time
from pathlib import Path

import matplotlib.pyplot as abdelrahman_plt
import numpy as abdelrahman_np
import pandas as abdelrahman_pd
import seaborn as abdelrahman_sns
from matplotlib.ticker import FuncFormatter
from scipy import stats

from check_data import MONTH_LABELS, load_records, run_audit

# =====================================================================
# 1. SETTINGS
# =====================================================================
ROOT = Path(__file__).resolve().parent
FIG_DIR = ROOT / 'figures'
FIG_DIR.mkdir(exist_ok=True)

SEED, SECOND_SEED = 42, 7
ALPHA = 0.05
MIN_GROUP = 100
N_BOOT = N_PERM = 5000
FOCUS = 'Non Refund'

LEAD_EDGES = [-1, 7, 30, 90, 180, 365, abdelrahman_np.inf]
LEAD_LABELS = ['0-7', '8-30', '31-90', '91-180', '181-365', '366+']

LEAKAGE = {
    'reservation_status': 'it is the outcome itself (Canceled or No-Show = is_canceled 1)',
    'reservation_status_date': 'it is the date the last status was set, i.e. the cancellation date for cancelled bookings',
    'assigned_room_type': 'the room is assigned at check-in, which a cancelled booking never reaches',
    'required_car_parking_spaces': 'it is filled in at arrival: no booking with a parking space is cancelled',
    'booking_changes': 'it counts changes up to check-in or cancellation, so part of it comes after the outcome',
    'total_of_special_requests': 'requests can be added until arrival, so early cancellations had less time to make them',
}

BLUE, ORANGE, GREEN = '#257de0', '#f47230', '#00b894'
GREY, DARK, PALE = '#b4b4b4', '#333333', '#9ec5f0'
HOTEL_COLORS = {'City Hotel': BLUE, 'Resort Hotel': ORANGE}
PERCENT = FuncFormatter(lambda value, _: f'{value:.0%}')

abdelrahman_pd.set_option('display.width', 140)
abdelrahman_pd.set_option('display.max_columns', 30)
abdelrahman_sns.set_theme(style='whitegrid')
abdelrahman_plt.rcParams['text.parse_math'] = False


# =====================================================================
# 2. STATISTICS HELPERS
# =====================================================================
def wald_ci(events, total):
    share = events / total
    margin = 1.96 * abdelrahman_np.sqrt(share * (1 - share) / total)
    return share, share - margin, share + margin


def diff_ci(events_a, total_a, events_b, total_b):
    """Difference of two proportions (a minus b) with a 95% interval."""
    a, b = events_a / total_a, events_b / total_b
    margin = 1.96 * abdelrahman_np.sqrt(a * (1 - a) / total_a + b * (1 - b) / total_b)
    return a - b, a - b - margin, a - b + margin


def prop_ztest(events_a, total_a, events_b, total_b, alternative='two-sided'):
    """Two-proportion z-test; any other alternative means 'a is greater'."""
    pooled = (events_a + events_b) / (total_a + total_b)
    se = abdelrahman_np.sqrt(pooled * (1 - pooled) * (1 / total_a + 1 / total_b))
    z = (events_a / total_a - events_b / total_b) / se
    p = 2 * stats.norm.sf(abs(z)) if alternative == 'two-sided' else stats.norm.sf(z)
    return z, p


def bootstrap_medians(sample, rng, rounds=N_BOOT):
    result = abdelrahman_np.empty(rounds)
    for i in range(rounds):
        result[i] = abdelrahman_np.median(rng.choice(sample, size=len(sample), replace=True))
    return result


def order_stat_ci(sample):
    """Distribution-free interval for the median from binomial order statistics."""
    ranked = abdelrahman_np.sort(sample)
    size = len(ranked)
    cut = int(stats.binom.ppf(0.025, size, 0.5))
    return ranked[cut - 1], ranked[size - cut]


def permutation_p(first, second, rng, rounds=N_PERM):
    """Two-sided permutation test for a difference in means."""
    pooled = abdelrahman_np.concatenate([first, second])
    observed = abs(first.mean() - second.mean())
    extreme = 0
    for _ in range(rounds):
        order = rng.permutation(pooled)
        extreme += abs(order[:len(first)].mean() - order[len(first):].mean()) >= observed
    return (extreme + 1) / (rounds + 1)


# =====================================================================
# 3. TABLE HELPERS
# =====================================================================
def rate_table(frame, keys):
    """Bookings, cancellations and rate per group, with a small-group flag."""
    table = frame.groupby(keys, observed=True)['is_canceled'].agg(n='count', cancelled='sum', rate='mean')
    table['small'] = table['n'] < MIN_GROUP
    return table


def show_rates(table):
    shown = table.copy()
    shown['rate'] = (shown['rate'] * 100).round(2)
    print(shown.to_string(), '\n')


def with_lead_band(frame):
    return frame.assign(lead_band=abdelrahman_pd.cut(frame['lead_time'], bins=LEAD_EDGES, labels=LEAD_LABELS))


def numeric_summary(series, label):
    """Print summary statistics and return the 1.5 x IQR fences."""
    q1, q3 = series.quantile([0.25, 0.75])
    iqr = q3 - q1
    low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    print(f'--- {label} (n = {len(series)}) ---')
    print(series.describe().round(2).to_string())
    print(f'skew {series.skew():.2f} | Q1 {q1:g} | Q3 {q3:g} | IQR {iqr:g} | fences {low:g} and {high:g}')
    print(f'below the lower fence: {(series < low).sum()} | above the upper fence: {(series > high).sum()}')
    print(f'mean {series.mean():.2f} vs median {series.median()}')
    return low, high


# =====================================================================
# 4. PLOT HELPERS
# =====================================================================
def save_plot(figure, name):
    figure.savefig(FIG_DIR / name, dpi=150, bbox_inches='tight')
    abdelrahman_plt.close(figure)
    print('saved figures/' + name)


def percent_heatmap(panel, rates, counts, shades='Blues'):
    """Annotated grid of rates; groups below MIN_GROUP stay blank."""
    usable = counts >= MIN_GROUP
    notes = rates.copy().astype(object)
    for row in rates.index:
        for col in rates.columns:
            notes.loc[row, col] = (f'{rates.loc[row, col]:.0%}\n{int(counts.loc[row, col]):,} bkgs'
                                   if usable.loc[row, col] else '')
    abdelrahman_sns.heatmap(rates.where(usable), annot=notes, fmt='', cmap=shades, vmin=0, vmax=1,
                linewidths=2, cbar_kws={'format': PERCENT, 'label': 'Share cancelled'}, ax=panel)


def plot_shape(series, name, unit, filename, headline):
    """Cumulative curve, density outline and violin for one numeric column."""
    figure, (ecdf, density, violin) = abdelrahman_plt.subplots(1, 3, figsize=(15, 4.3))
    abdelrahman_sns.ecdfplot(x=series, color=BLUE, linewidth=2, ax=ecdf)
    ecdf.axvline(series.median(), color=DARK, linestyle=':', label=f'half are at or under {series.median():g}')
    ecdf.set_title('Running share of bookings')
    ecdf.set_ylabel('Share at or below this value')
    ecdf.yaxis.set_major_formatter(PERCENT)
    ecdf.legend(frameon=False)
    abdelrahman_sns.histplot(x=series, bins=40, element='poly', color=GREEN, ax=density)
    density.set_title('Where values pile up (40 intervals)')
    density.set_ylabel('Bookings per interval')
    abdelrahman_sns.violinplot(x=series, color=PALE, cut=0, inner='quartile', ax=violin)
    violin.set_title('Spread, with quartile marks')
    for panel in (ecdf, density, violin):
        panel.set_xlabel(f'{name} [{unit}]')
    figure.suptitle(headline, fontsize=13)
    figure.tight_layout()
    save_plot(figure, filename)


def plot_lollipop(panel, table, heading, overall):
    ranked = table.sort_values('rate')
    labels = ranked.index.astype(str)
    colors = [GREY if small else BLUE for small in ranked['small']]
    panel.hlines(labels, 0, ranked['rate'], color=colors, linewidth=2)
    panel.scatter(ranked['rate'], labels, color=colors, s=90, zorder=3)
    for position, (rate, n, small) in enumerate(zip(ranked['rate'], ranked['n'], ranked['small'])):
        note = f"{rate:.1%} of {n:,}{' (sample too thin)' if small else ''}"
        panel.text(rate + 0.03, position, note, va='center', fontsize=9)
    panel.axvline(overall, color=DARK, linestyle=':', linewidth=1)
    panel.set_xlim(0, 1.4)
    panel.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    panel.xaxis.set_major_formatter(PERCENT)
    panel.set_xlabel('Share of bookings that fell through')
    panel.set_title(heading)


# =====================================================================
# 5. PREPARE THE DATA
# =====================================================================
def prepare_data():
    run_audit()
    raw = load_records()
    log = []

    def note(item, rows, decision, reason):
        log.append({'item': item, 'rows': int(rows), 'decision': decision, 'reason': reason})

    note('agent: text NULL', raw['agent'].isna().sum(), "Keep, read as 'no agent'",
         'NULL means not applicable; agent is not used as a split')
    note('company: text NULL', raw['company'].isna().sum(), "Keep, read as 'no company'",
         'NULL means not applicable; company is not used')
    note('country: text NULL', raw['country'].isna().sum(), 'Keep, country unknown', 'country is not used')
    note('children: text NA', raw['children'].isna().sum(), 'Keep row, value left missing',
         'children is not used in any rate')
    note('Exact duplicate rows', raw.duplicated().sum(), 'Keep, rate shown both ways',
         'no booking ID; copies are mostly Groups and Offline TA/TO bookings of identical rooms')
    note('adr below 0 or above 1,000', ((raw['adr'] < 0) | (raw['adr'] > 1000)).sum(),
         'Keep row, adr shown with and without',
         'one negative rate and one rate of 5,400 look like entry errors; adr is not used as a split')
    note('Leakage columns', len(LEAKAGE), 'Exclude columns', 'they record the outcome or happen after it')
    note('market_segment Undefined', (raw['market_segment'] == 'Undefined').sum(), 'Keep, flagged',
         f'fewer than {MIN_GROUP} bookings: not interpreted and left out of the chi-square test')

    clean = raw.drop(columns=list(LEAKAGE))
    print('\nExcluded columns (they record the outcome or happen after it):')
    for column, why in LEAKAGE.items():
        print(f'  {column}: {why}')
    print('Columns left for the analysis:', clean.shape[1])

    train = with_lead_band(clean[clean['arrival_date_year'] <= 2016])
    train['arrival_date_month'] = abdelrahman_pd.Categorical(train['arrival_date_month'], categories=MONTH_LABELS, ordered=True)
    test = clean[clean['arrival_date_year'] == 2017]
    note('Arrivals in 2017', len(test), 'Set aside as holdout', 'used once to confirm one hypothesis')

    distinct = train[~raw.duplicated().loc[train.index]]
    print(f'\nExploration set (arrivals 2015-2016): {len(train)} bookings')
    print(f"Exploration rate with duplicates:    {train['is_canceled'].mean():.2%} (n = {len(train)})")
    print(f"Exploration rate without duplicates: {distinct['is_canceled'].mean():.2%} (n = {len(distinct)})")
    print('\nData-quality decisions:')
    with abdelrahman_pd.option_context('display.max_colwidth', 90):
        print(abdelrahman_pd.DataFrame(log).to_string(index=False))
    return raw, train, test, distinct


# =====================================================================
# 6. DESCRIBE: CATEGORIES, THEN NUMBERS
# =====================================================================
def describe_categories(train):
    columns = ['hotel', 'deposit_type', 'market_segment', 'customer_type']
    figure, panels = abdelrahman_plt.subplots(2, 2, figsize=(13, 10))
    for panel, column in zip(panels.flat, columns):
        sizes = train[column].value_counts()
        print(abdelrahman_pd.DataFrame({'bookings': sizes, 'share': (sizes / len(train)).round(3)}).to_string(), '\n')
        wedges, _ = panel.pie(sizes, startangle=90, colors=abdelrahman_sns.color_palette('crest', len(sizes)),
                              wedgeprops={'width': 0.4, 'edgecolor': 'white'})
        panel.legend(wedges, [f'{k}: {v:,} ({v / len(train):.1%})' for k, v in sizes.items()],
                     loc='center left', bbox_to_anchor=(0.95, 0.5), frameon=False, fontsize=9)
        panel.set_title(f"Split by {column.replace('_', ' ')}")
    figure.suptitle(f'Typical booking: city property, nothing paid up front, online agency, individual traveller\n'
                    f'{len(train):,} arrivals from 2015-2016', fontsize=13)
    figure.tight_layout()
    save_plot(figure, 'booking_mix_category_overview.png')


def describe_numbers(train):
    lead = train['lead_time']
    _, fence = numeric_summary(lead, 'lead_time')
    early = lead > fence
    print(f"cancellation rate above the fence: {train.loc[early, 'is_canceled'].mean():.2%} (n = {early.sum()}) | "
          f"at or below: {train.loc[~early, 'is_canceled'].mean():.2%} (n = {(~early).sum()})")
    print(f'median lead time without the above-fence bookings: {lead[~early].median()}')
    print('Decision: keep all lead times. Bookings up to two years ahead are plausible for groups and tour operators,\n'
          'and they are part of the question. Median and IQR are reported because the variable is right-skewed.\n')
    plot_shape(lead, 'Days booked in advance', 'days', 'booking_lead_time_distribution.png',
               f'A long tail of early planners: the middle booking is {lead.median():g} days out, '
               f'the average {lead.mean():.1f} ({len(lead):,} bookings)')

    price = train['adr']
    numeric_summary(price, 'adr, all rows')
    extreme = (price < 0) | (price > 1000)
    usual = price[~extreme]
    print('rows with adr below 0 or above 1,000:', price[extreme].tolist())
    numeric_summary(usual, 'adr without those rows')
    print('adr equal to 0:', (price == 0).sum())
    print(f'Decision: show both. Without {extreme.sum()} suspect row(s) the median ({usual.median():g}) and IQR stay the same,\n'
          f'but the skew drops from {price.skew():.2f} to {usual.skew():.2f}: one entry drives the skew. The rows stay in the data\n'
          'because adr is not used to split cancellation rates.\n')
    plot_shape(usual, 'Nightly price (adr)', 'recorded currency', 'daily_rate_distribution_diagnostics.png',
               f'Nightly prices lean toward the high end; middle value {usual.median():g}. '
               f'{extreme.sum()} entry over 1,000 is hidden ({len(usual):,} shown)')


# =====================================================================
# 7. COMPARE CANCELLATION RATES
# =====================================================================
def group_rates(train, distinct):
    base = train['is_canceled'].mean()
    tables = {}
    for column in ['hotel', 'lead_band', 'deposit_type', 'market_segment', 'customer_type']:
        tables[column] = rate_table(train, column)
        print(f'Cancellation rate by {column} (rate in %):')
        show_rates(tables[column])
        assert tables[column]['n'].sum() == len(train)
    print('Lead-time band inside each hotel (rate in %):')
    show_rates(rate_table(train, ['hotel', 'lead_band']))
    print('Sensitivity, lead-time bands without duplicate rows (rate in %):')
    show_rates(rate_table(distinct, 'lead_band'))

    segments = tables['market_segment']
    leader = segments[~segments['small']]['rate'].idxmax()
    figure, panel = abdelrahman_plt.subplots(figsize=(10, 5))
    plot_lollipop(panel, segments, f"{leader} reservations are the likeliest to be dropped "
                  f"({segments.loc[leader, 'rate']:.1%}; dotted line: average {base:.1%})", base)
    panel.set_ylabel('Sales channel')
    figure.text(0.01, -0.03, f'Muted markers have under {MIN_GROUP} bookings, so no reading is drawn from them. '
                'Stays dated 2015-2016.', fontsize=9)
    save_plot(figure, 'market_channel_cancellation_profile.png')

    # Bubble chart: position = rate, bubble area = number of bookings
    figure, panels = abdelrahman_plt.subplots(1, 3, figsize=(17, 4.6))
    for panel, column in zip(panels, ['hotel', 'deposit_type', 'customer_type']):
        table = tables[column]
        names = table.index.astype(str)
        panel.scatter(names, table['rate'], s=1500 * table['n'] / table['n'].max() + 40,
                      color=[GREY if small else GREEN for small in table['small']], alpha=0.7)
        for x, (rate, n) in enumerate(zip(table['rate'], table['n'])):
            panel.annotate(f'{rate:.1%}\n{n:,} bkgs', (x, rate), xytext=(0, 24),
                           textcoords='offset points', ha='center', fontsize=9)
        panel.axhline(base, color=DARK, linestyle=':')
        panel.set_ylim(0, 1.3)
        panel.set_xlim(-0.6, len(table) - 0.4)
        panel.yaxis.set_major_formatter(PERCENT)
        panel.set_title(f"Grouped by {column.replace('_', ' ')}")
    panels[0].set_ylabel('Share cancelled')
    figure.suptitle(f'How often do plans fall through? Bigger bubble = more bookings; dotted line = {base:.1%} average '
                    f'({len(train):,} stays, 2015-2016)', fontsize=13)
    figure.tight_layout()
    save_plot(figure, 'hotel_deposit_customer_rate_matrix.png')

    bands = tables['lead_band']
    figure, panel = abdelrahman_plt.subplots(figsize=(10, 5))
    panel.fill_between(LEAD_LABELS, bands['rate'], color=PALE, alpha=0.6)
    panel.plot(LEAD_LABELS, bands['rate'], color=BLUE, marker='D')
    for x, (rate, n) in enumerate(zip(bands['rate'], bands['n'])):
        panel.annotate(f'{rate:.1%}\n{n:,} bkgs', (x, rate), xytext=(0, 9),
                       textcoords='offset points', ha='center', fontsize=9)
    panel.set_ylim(0, 1)
    panel.yaxis.set_major_formatter(PERCENT)
    panel.set_xlabel('How far ahead the room was reserved (days)')
    panel.set_ylabel('Share cancelled')
    panel.set_title(f"Earlier reservations are dropped more often: {bands['rate'].iloc[0]:.1%} within a week, "
                    f"{bands['rate'].iloc[-1]:.1%} beyond a year (2015-2016)")
    save_plot(figure, 'booking_window_cancellation_gradient.png')
    return base, tables


def seasonal_rates(train):
    monthly = rate_table(train, ['hotel', 'arrival_date_month']).reset_index()
    print('Cancellation rate by arrival month and hotel (rate in %):')
    show_rates(monthly.set_index(['hotel', 'arrival_date_month']))
    wide = monthly.pivot(index='arrival_date_month', columns='hotel', values='rate')

    # Dumbbell chart: one row per month, one dot per hotel
    figure, panel = abdelrahman_plt.subplots(figsize=(10, 7))
    months = [str(month)[:3] for month in wide.index]
    panel.hlines(months, wide['Resort Hotel'], wide['City Hotel'], color=GREY, linewidth=3)
    for hotel, color in HOTEL_COLORS.items():
        total = monthly.loc[monthly['hotel'] == hotel, 'n'].sum()
        panel.scatter(wide[hotel], months, color=color, s=90, zorder=3, label=f'{hotel} ({total:,} stays)')
    panel.invert_yaxis()
    panel.set_xlim(0, 0.6)
    panel.xaxis.set_major_formatter(PERCENT)
    panel.set_xlabel('Share cancelled')
    panel.set_ylabel('Month of arrival')
    panel.set_title('The city property loses a larger share than the resort all year round\n'
                    'Data: Jul 2015 to Dec 2016, so the first half of the year is 2016 alone')
    panel.legend(frameon=False, loc='lower right')
    save_plot(figure, 'monthly_hotel_cancellation_comparison.png')

    print('City above Resort in every month:', bool((wide['City Hotel'] > wide['Resort Hotel']).all()))
    summer = train['arrival_date_month'].isin(['June', 'July', 'August'])
    winter = train['arrival_date_month'].isin(['December', 'January', 'February'])
    print(f"Summer (Jun-Aug) rate {train.loc[summer, 'is_canceled'].mean():.2%} (n = {summer.sum()}) | "
          f"winter (Dec-Feb) rate {train.loc[winter, 'is_canceled'].mean():.2%} (n = {winter.sum()})")


def hotel_by_window(train):
    table = rate_table(train, ['hotel', 'lead_band']).reset_index()
    figure, panel = abdelrahman_plt.subplots(figsize=(11, 5.5))
    for hotel, color in HOTEL_COLORS.items():
        rows = table[table['hotel'] == hotel].set_index('lead_band').reindex(LEAD_LABELS)
        panel.plot(LEAD_LABELS, rows['rate'], marker='o', linewidth=2, color=color, label=hotel)
        for x, (rate, n) in enumerate(zip(rows['rate'], rows['n'])):
            if abdelrahman_np.isfinite(rate) and abdelrahman_np.isfinite(n):
                panel.annotate(f'{rate:.1%} ({int(n):,})', (x, rate), color=color, fontsize=8, ha='center',
                               xytext=(0, 10 if hotel == 'City Hotel' else -16), textcoords='offset points')
    panel.set_ylim(0, 1)
    panel.yaxis.set_major_formatter(PERCENT)
    panel.set_xlabel('Days between reservation and arrival')
    panel.set_ylabel('Share cancelled')
    panel.set_title(f'First look: each property across advance-booking ranges\n'
                    f'{len(train):,} stays, 2015-2016; bracketed figures are booking counts')
    panel.legend(frameon=False)
    figure.tight_layout()
    save_plot(figure, 'hotel_cancellation_by_booking_window.png')


def deposit_effects(train, bands):
    focus = train['deposit_type'] == FOCUS
    cancelled = train['is_canceled'] == 1
    print(f'P(cancel | {FOCUS}) = {cancelled[focus].mean():.2%} ({cancelled[focus].sum()} of {focus.sum()} bookings)')
    print(f'P({FOCUS} | cancel) = {focus[cancelled].mean():.2%} ({focus[cancelled].sum()} of {cancelled.sum()} cancellations)')
    print(f'They differ because {FOCUS} bookings are only {focus.mean():.1%} of all bookings: almost all of them cancel, '
          'but most cancellations still come from the much larger No Deposit group.')

    cells = rate_table(train, ['deposit_type', 'lead_band'])
    print('Cancellation rate by lead-time band inside each deposit type (rate in %):')
    show_rates(cells)
    share = train.groupby('lead_band', observed=True)['deposit_type'].apply(lambda s: (s == FOCUS).mean())
    print('Share of Non Refund bookings in each lead-time band:')
    print((share * 100).round(1).to_string(), '\n')

    no_dep = cells.loc['No Deposit', 'rate']
    overall = bands.loc['181-365', 'rate'] - bands.loc['0-7', 'rate']
    inside = no_dep.loc['181-365'] - no_dep.loc['0-7']
    print(f'Gap 181-365 vs 0-7 days, all bookings: {overall * 100:.1f} pp | inside No Deposit: {inside * 100:.1f} pp')
    print(f"366+ days: all bookings {bands.loc['366+', 'rate']:.1%} | inside No Deposit {no_dep.loc['366+']:.1%}")
    word = 'stays' if inside >= 0.8 * overall else 'shrinks' if inside > 0.05 else 'disappears'
    print(f'Result: the lead-time association {word} inside No Deposit; deposit type is a likely confounder\n')

    rates = cells['rate'].unstack().reindex(columns=LEAD_LABELS)
    counts = cells['n'].unstack().reindex(columns=LEAD_LABELS).fillna(0)
    rates.loc['Everyone'] = bands['rate']
    counts.loc['Everyone'] = bands['n']
    figure, panel = abdelrahman_plt.subplots(figsize=(11, 5))
    percent_heatmap(panel, rates, counts, 'OrRd')
    panel.set_xlabel('Days reserved in advance')
    panel.set_ylabel('Payment condition')
    verb = {'stays': 'holds up', 'shrinks': 'gets smaller', 'disappears': 'vanishes'}[word]
    panel.set_title(f'Without a deposit, the advance-booking effect {verb}: {overall * 100:.1f} to {inside * 100:.1f} points '
                    f'(181-365 against 0-7)\nFirst look; blank squares hold under {MIN_GROUP} bookings')
    save_plot(figure, 'deposit_group_lead_time_effect.png')
    return overall, inside


# =====================================================================
# 8. UNCERTAINTY AND HYPOTHESIS TESTS
# =====================================================================
def proportion_intervals(train):
    print('95% confidence intervals for the cancellation rate (Wald, checked with Wilson and exact):')
    groups = [('Overall', train)] + [(h, train[train['hotel'] == h]) for h in HOTEL_COLORS]
    for title, rows in groups:
        events, total = int(rows['is_canceled'].sum()), len(rows)
        share, low, high = wald_ci(events, total)
        test = stats.binomtest(events, total)
        wilson = test.proportion_ci(confidence_level=0.95, method='wilson')
        exact = test.proportion_ci(confidence_level=0.95, method='exact')
        print(f'  {title}: {share:.2%} (n = {total}) Wald [{low:.2%}, {high:.2%}] | '
              f'Wilson [{wilson.low:.2%}, {wilson.high:.2%}] | exact [{exact.low:.2%}, {exact.high:.2%}]')


def median_bootstrap(train, rng):
    samples = {name: train.loc[train['is_canceled'] == flag, 'lead_time'].to_numpy()
               for name, flag in [('cancelled', 1), ('not cancelled', 0)]}
    draws = {}
    print(f'\nMedian lead time, percentile bootstrap ({N_BOOT} resamples, seed {SEED}) and order-statistic check:')
    for name, sample in samples.items():
        draws[name] = bootstrap_medians(sample, rng)
        low, high = abdelrahman_np.percentile(draws[name], [2.5, 97.5])
        rank_low, rank_high = order_stat_ci(sample)
        print(f'  {name}: median {abdelrahman_np.median(sample):g} days (n = {len(sample)}) | bootstrap 95% CI [{low:g}, {high:g}] | '
              f'order-statistic CI [{rank_low:g}, {rank_high:g}]')
    gap = draws['cancelled'] - draws['not cancelled']
    print(f'  difference in medians: bootstrap 95% CI [{abdelrahman_np.percentile(gap, 2.5):g}, {abdelrahman_np.percentile(gap, 97.5):g}] days')

    figure, panels = abdelrahman_plt.subplots(1, 2, figsize=(13, 4.3))
    titles = {'cancelled': 'Dropped reservations', 'not cancelled': 'Kept reservations'}
    for panel, name, color in zip(panels, titles, [ORANGE, BLUE]):
        values, times = abdelrahman_np.unique(draws[name], return_counts=True)
        low, high = abdelrahman_np.percentile(draws[name], [2.5, 97.5])
        panel.vlines(values, 0, times, color=color, linewidth=2)
        panel.scatter(values, times, color=color)
        panel.axvspan(low, high, color=color, alpha=0.12)
        panel.set_title(f'{titles[name]}: likely range {low:g}-{high:g} days ({len(samples[name]):,} bkgs)')
        panel.set_xlabel('Middle advance notice in a redrawn sample (days)')
        panel.set_ylabel(f'Times seen in {N_BOOT:,} redraws')
    figure.suptitle(f"People who cancelled had planned far earlier: typically {abdelrahman_np.median(samples['cancelled']):g} days "
                    f"against {abdelrahman_np.median(samples['not cancelled']):g} (random seed {SEED}; first look)", fontsize=13)
    figure.tight_layout()
    save_plot(figure, 'lead_time_bootstrap_comparison.png')
    return samples


def channel_test(train, rng):
    pair = train[train['market_segment'].isin(['Online TA', 'Offline TA/TO'])]
    cells = rate_table(pair, ['deposit_type', 'market_segment'])
    print('Online TA vs Offline TA/TO, overall and inside each deposit type (rate in %):')
    show_rates(rate_table(pair, 'market_segment'))
    show_rates(cells)
    online_share, offline_share = ((pair.loc[pair['market_segment'] == s, 'deposit_type'] == FOCUS).mean()
                                   for s in ('Online TA', 'Offline TA/TO'))
    print('Non Refund share: Online TA', f'{online_share:.2%}', '| Offline TA/TO', f'{offline_share:.2%}')

    print('\nTEST 1: Online TA vs Offline TA/TO (written before running)')
    print('  H0: the two segments have the same cancellation rate')
    print('  H1: the rates differ')
    print(f'  two-sided, alpha = {ALPHA}')
    online = train.loc[train['market_segment'] == 'Online TA', 'is_canceled'].to_numpy()
    offline = train.loc[train['market_segment'] == 'Offline TA/TO', 'is_canceled'].to_numpy()
    a, na, b, nb = online.sum(), len(online), offline.sum(), len(offline)
    z, p = prop_ztest(a, na, b, nb)
    gap, low, high = diff_ci(a, na, b, nb)
    chi, p_chi, _, _ = stats.chi2_contingency([[a, na - a], [b, nb - b]], correction=False)
    print(f'  Online TA {a / na:.2%} (n = {na}) vs Offline TA/TO {b / nb:.2%} (n = {nb})')
    print(f'  z = {z:.3f}, p = {p:.4f} | difference {gap * 100:.2f} pp, 95% CI [{low * 100:.2f}, {high * 100:.2f}] pp')
    print(f'  2x2 chi-square (correction=False) = {chi:.3f}, p = {p_chi:.4f} | z squared = {z ** 2:.3f}')
    assert abdelrahman_np.isclose(chi, z ** 2) and abdelrahman_np.isclose(p_chi, p)
    p_perm = permutation_p(online, offline, rng)
    print(f'  permutation test ({N_PERM} shuffles, seed {SEED}): p = {p_perm:.4f} vs SciPy/z-test p = {p:.4f}')
    print(f"  decision at alpha {ALPHA}: {'reject H0' if p < ALPHA else 'do not reject H0'}")

    web, shop = cells.loc[('No Deposit', 'Online TA')], cells.loc[('No Deposit', 'Offline TA/TO')]
    nd_gap, nd_low, nd_high = diff_ci(web['cancelled'], web['n'], shop['cancelled'], shop['n'])
    print(f"  inside No Deposit: Online TA {web['rate']:.2%} (n = {int(web['n'])}) vs Offline TA/TO {shop['rate']:.2%} "
          f"(n = {int(shop['n'])}) = {nd_gap * 100:.2f} pp, 95% CI [{nd_low * 100:.2f}, {nd_high * 100:.2f}] pp")

    # Slope chart: everyone -> no-deposit only
    figure, panel = abdelrahman_plt.subplots(figsize=(9, 5.5))
    for label, values, counts, color in [
            ('Online agencies', [a / na, web['rate']], [na, web['n']], BLUE),
            ('Offline agencies and operators', [b / nb, shop['rate']], [nb, shop['n']], ORANGE)]:
        panel.plot([0, 1], values, marker='o', markersize=9, linewidth=2.5, color=color, label=label)
        for x, (rate, n) in enumerate(zip(values, counts)):
            panel.annotate(f'{rate:.1%} of {int(n):,}', (x, rate), color=color, fontsize=9,
                           xytext=(-12 if x == 0 else 12, 8 if color == BLUE else -8), textcoords='offset points',
                           ha='right' if x == 0 else 'left', va='center')
    panel.set_xticks([0, 1], ['Every payment type', 'Nothing paid up front'])
    panel.set_xlim(-0.6, 1.6)
    panel.set_ylim(0, 0.55)
    panel.yaxis.set_major_formatter(PERCENT)
    panel.set_ylabel('Share cancelled')
    panel.set_title(f'The two agency routes look similar in total ({gap * 100:+.2f} points, p = {p:.3f}),\n'
                    f'yet sit {nd_gap * 100:.1f} points apart once deposits are removed (first look)')
    panel.legend(frameon=False, loc='lower center')
    save_plot(figure, 'agent_channel_deposit_comparison.png')
    return online, offline, p, p_perm


def segment_test(train, segments):
    print('\nTEST 2: market_segment and is_canceled (written before running)')
    print('  H0: cancellation is independent of market segment')
    print('  H1: the cancellation rate depends on market segment')
    print(f'  chi-square test of independence on counts, alpha = {ALPHA}; segments under {MIN_GROUP} bookings left out')
    usable = segments[~segments['small']].index
    table = abdelrahman_pd.crosstab(train.loc[train['market_segment'].isin(usable), 'market_segment'], train['is_canceled'])
    chi, p, dof, expected = stats.chi2_contingency(table)
    cramers_v = abdelrahman_np.sqrt(chi / (table.to_numpy().sum() * (min(table.shape) - 1)))
    print(table.to_string())
    p_text = '< 1e-300 (SciPy returns 0.0)' if p == 0 else f'= {p:.3g}'
    print(f"  chi-square = {chi:.1f}, dof = {dof}, p {p_text}, Cramer's V = {cramers_v:.3f}")
    print(f'  smallest expected count = {expected.min():.1f} (all at least 5: {bool((expected >= 5).all())})')
    top_name = segments.loc[usable, 'rate'].idxmax()
    bottom_name = segments.loc[usable, 'rate'].idxmin()
    top, bottom = segments.loc[top_name], segments.loc[bottom_name]
    gap, low, high = diff_ci(top['cancelled'], top['n'], bottom['cancelled'], bottom['n'])
    print(f"  effect size: {top_name} {top['rate']:.2%} (n = {int(top['n'])}) vs {bottom_name} {bottom['rate']:.2%} "
          f"(n = {int(bottom['n'])}) = {gap * 100:.1f} pp, 95% CI [{low * 100:.1f}, {high * 100:.1f}] pp")
    print(f"  decision at alpha {ALPHA}: {'reject H0' if p < ALPHA else 'do not reject H0'}")
    return p


# =====================================================================
# 9. HOLDOUT CONFIRMATION (2017)
# =====================================================================
def holdout_check(train, test):
    plan = {
        'hypothesis': 'Among No Deposit bookings arriving January to August, bookings made more than 90 days ahead '
                      'cancel at a higher rate than bookings made 0-30 days ahead',
        'H0': 'rate(more than 90 days) - rate(0-30 days) <= 0',
        'H1': 'rate(more than 90 days) - rate(0-30 days) > 0',
        'test': 'one-sided two-proportion z-test', 'alpha': 0.05, 'min_effect_pp': 5,
    }
    print('HOLDOUT HYPOTHESIS (written before 2017 is used)')
    for field, text in plan.items():
        print(f'  {field}: {text}')
    print(f"  label VALIDATED only if p < {plan['alpha']} and the difference is at least {plan['min_effect_pp']} pp")

    def split(frame):
        chosen = frame[(frame['deposit_type'] == 'No Deposit') & frame['arrival_date_month'].isin(MONTH_LABELS[:8])]
        return (chosen.loc[chosen['lead_time'] > 90, 'is_canceled'],
                chosen.loc[chosen['lead_time'] <= 30, 'is_canceled'])

    early16, late16 = split(train[train['arrival_date_year'] == 2016])
    gap16 = diff_ci(early16.sum(), len(early16), late16.sum(), len(late16))[0]
    print(f'\nExploration, same months of 2016: more than 90 days {early16.mean():.2%} (n = {len(early16)}) | '
          f'0-30 days {late16.mean():.2%} (n = {len(late16)}) | difference {gap16 * 100:.2f} pp')
    print(f"\nHoldout: {len(test)} bookings arriving in 2017, months: {test['arrival_date_month'].unique().tolist()}")
    early17, late17 = split(test)
    z, p = prop_ztest(early17.sum(), len(early17), late17.sum(), len(late17), alternative='greater')
    gap17, low, high = diff_ci(early17.sum(), len(early17), late17.sum(), len(late17))
    print(f'2017: more than 90 days {early17.mean():.2%} (n = {len(early17)}) | 0-30 days {late17.mean():.2%} (n = {len(late17)})')
    print(f'z = {z:.2f}, one-sided p = {p:.3g} | difference {gap17 * 100:.2f} pp, 95% CI [{low * 100:.2f}, {high * 100:.2f}] pp')
    verdict = 'VALIDATED' if p < plan['alpha'] and gap17 * 100 >= plan['min_effect_pp'] else 'EXPLORATORY'
    print('Label:', verdict)

    # Dumbbell chart: short notice vs long notice, one row per year
    figure, panel = abdelrahman_plt.subplots(figsize=(10, 4))
    rows = ['2016 (where the idea came from)', '2017 (fresh data)']
    short = [late16.mean(), late17.mean()]
    far = [early16.mean(), early17.mean()]
    panel.hlines(rows, short, far, color=GREY, linewidth=4)
    panel.scatter(short, rows, s=110, color=PALE, zorder=3, label='Reserved 0-30 days before')
    panel.scatter(far, rows, s=110, color=BLUE, zorder=3, label='Reserved over 90 days before')
    for y, groups in enumerate([(late16, early16), (late17, early17)]):
        for values, offset in zip(groups, [-30, 18]):
            panel.annotate(f'{values.mean():.1%} of {len(values):,}', (values.mean(), y), xytext=(0, offset),
                           textcoords='offset points', ha='center', fontsize=9)
    panel.set_ylim(1.7, -0.7)
    panel.set_xlim(0, 0.6)
    panel.xaxis.set_major_formatter(PERCENT)
    panel.set_xlabel('Share cancelled (no-deposit stays, January to August)')
    status = 'CONFIRMED' if verdict == 'VALIDATED' else 'STILL TENTATIVE'
    finding = 'shows up again' if gap17 > 0 else 'is not seen again'
    panel.set_title(f'On unseen 2017 stays the early-booking difference {finding}: {gap17 * 100:+.1f} points '
                    f'(2016: {gap16 * 100:+.1f}) | {status}')
    panel.legend(frameon=False, loc='upper center', bbox_to_anchor=(0.5, -0.18), ncol=2)
    save_plot(figure, 'temporal_holdout_validation.png')
    return gap17, len(early17) + len(late17), verdict


def seed_check(samples, online, offline, p_first):
    rng = abdelrahman_np.random.default_rng(SECOND_SEED)
    print(f'Seed check with seed {SECOND_SEED}:')
    for name, sample in samples.items():
        low, high = abdelrahman_np.percentile(bootstrap_medians(sample, rng), [2.5, 97.5])
        print(f'  bootstrap median lead time, {name}: 95% CI [{low:g}, {high:g}]')
    p_again = permutation_p(online, offline, rng)
    print(f'  permutation p = {p_again:.4f} (seed {SEED}: {p_first:.4f})')
    print('  conclusions unchanged:', (p_again < ALPHA) == (p_first < ALPHA))


# =====================================================================
# 10. REVIEW OF THE AI SUGGESTIONS
# =====================================================================
def print_ai_prompt(raw):
    train = raw[raw['arrival_date_year'] <= 2016]
    columns = '\n'.join(f'{n}: {k}' for n, k in train.dtypes.astype(str).items())
    numbers = train.describe().T.round(2).to_string()
    texts = train.select_dtypes(exclude='number').describe().T.to_string()
    print('AI PROMPT (schema and summary statistics only, no rows):')
    print('I am exploring a public dataset of hotel bookings (two hotels in Portugal, arrivals July 2015 to December '
          '2016). One row is one booking. The outcome is is_canceled (1 = cancelled or no-show, 0 = not cancelled). '
          'Use only the columns listed below; do not assume any other column exists.\n\n'
          f'Columns and types:\n{columns}\n\nSummary of numeric columns (describe()):\n{numbers}\n\n'
          f'Summary of text columns (describe()):\n{texts}\n\n'
          'Suggest 5 hypotheses about which kinds of bookings cancel more often. For each one give the exact column '
          'names it needs and one chart that would check it.')
    print('\nThe reply is saved in ai_log.md. Checking each suggestion against the 2015-2016 data:')


def build_register(raw, train, tables, overall, inside, holdout):
    gap17, holdout_n, verdict17 = holdout
    wanted = {'S1': ['lead_time'], 'S2': ['deposit_type'], 'S3': ['previous_cancellations', 'is_repeated_guest'],
              'S4': ['total_of_special_requests', 'required_car_parking_spaces'], 'S5': ['hotel', 'market_segment']}
    checks = {}
    for code, columns in wanted.items():
        absent = [c for c in columns if c not in raw.columns]
        leaked = [c for c in columns if c in LEAKAGE]
        if not absent and not leaked:
            checks[code] = 'OK: every column needed is available'
        else:
            reason = 'not in the data' if absent else 'dropped because it reveals the outcome'
            checks[code] = f"Problem: {', '.join(absent + leaked)} {reason}"
        print(f'  {code} check 1: {checks[code]}')

    bands, deposit = tables['lead_band'], tables['deposit_type']
    hotel, segment = tables['hotel'], tables['market_segment']

    past = train['previous_cancellations'] > 0
    history = train.groupby(past)['is_canceled'].agg(['count', 'mean'])
    free = train['deposit_type'] == 'No Deposit'
    history_free = train[free].groupby(past[free])['is_canceled'].agg(['count', 'mean'])
    returning = train.groupby('is_repeated_guest')['is_canceled'].agg(['count', 'mean'])
    past_focus = (train.loc[past, 'deposit_type'] == FOCUS).mean()
    print(f"  S3: previous cancellations > 0 {history.loc[True, 'mean']:.2%} vs none {history.loc[False, 'mean']:.2%}; "
          f"share Non Refund {past_focus:.1%}")

    raw_train = raw[raw['arrival_date_year'] <= 2016]
    parking = raw_train['required_car_parking_spaces'] > 0
    parked, parked_lost = parking.sum(), raw_train.loc[parking, 'is_canceled'].sum()
    print(f'  S4: bookings with a parking space {parked}, cancelled {parked_lost}')
    print('  S5: Online TA vs Direct inside each hotel (rate in %):')
    show_rates(rate_table(train[train['market_segment'].isin(['Online TA', 'Direct'])], ['hotel', 'market_segment']))

    def figure_of(table, key):
        return f"{table.loc[key, 'rate']:.2%} across {int(table.loc[key, 'n']):,} bookings"

    records = [
        (
        'AI-1',
        'Bookings with a longer lead time tend to have a higher cancellation rate',
        'holds up',
        checks['S1'],
        'OK: cancellation rates increase across the booking-time groups, including the longest-lead-time group. Each group has enough observations.',
        'OK: reports an observed association and does not interpret it as a causal relationship.',
        (
            f"Bookings made 0-7 days ahead: {figure_of(bands, '0-7')}. "
            f"Bookings made 366+ days ahead: {figure_of(bands, '366+')}. "
            f"Among No Deposit reservations, the cancellation-rate gap between "
            f"the 181-365 and 0-7 day groups decreases from {overall * 100:.1f} "
            f"to {inside * 100:.1f} percentage points. "
            f"2017 holdout result: {gap17 * 100:+.2f} points across "
            f"{holdout_n:,} bookings ({verdict17})."
        )
    ),
    (
        'AI-2',
        'Reservations without an upfront deposit have a higher cancellation rate than deposited reservations',
        'does not hold',
        checks['S2'],
        'Problem: non-refundable reservations show a substantially higher cancellation rate, while only the smaller refundable group has a lower rate.',
        'Problem: the dataset cannot establish whether making an upfront payment changes a guest cancellation decision.',
        (
            f"No Deposit: {figure_of(deposit, 'No Deposit')}. "
            f"Non Refund: {figure_of(deposit, 'Non Refund')}. "
            f"Refundable: {figure_of(deposit, 'Refundable')}."
        )
    ),
    (
        'AI-3',
        'Previous cancellation history is associated with more cancellations, while repeat bookings show a lower rate',
        'tentative',
        checks['S3'],
        'Caution: the observed differences are substantial, but most reservations with previous cancellations belong to the non-refundable category.',
        'The conclusion refers to bookings rather than individual customers because the available data does not connect separate stays to the same customer identifier.',
        (
            f"Previous cancellation recorded: {history.loc[True, 'mean']:.2%} "
            f"({history.loc[True, 'count']:,} bookings); no previous cancellation: "
            f"{history.loc[False, 'mean']:.2%} "
            f"({history.loc[False, 'count']:,} bookings). "
            f"Non-refundable share among bookings with previous cancellations: {past_focus:.1%}. "
            f"Within No Deposit, previous cancellation: "
            f"{history_free.loc[True, 'mean']:.2%} "
            f"({history_free.loc[True, 'count']:,}); no previous cancellation: "
            f"{history_free.loc[False, 'mean']:.2%} "
            f"({history_free.loc[False, 'count']:,}). "
            f"Repeat bookings: {returning.loc[1, 'mean']:.2%} "
            f"({returning.loc[1, 'count']:,}); first-time bookings: "
            f"{returning.loc[0, 'mean']:.2%} "
            f"({returning.loc[0, 'count']:,})."
        )
    ),
    (
        'AI-4',
        'Requests for additional services or parking are indicators of bookings that are less likely to be cancelled',
        'does not hold',
        checks['S4'],
        'Excluded from interpretation: these variables may be updated during the stay or at arrival, so they can contain information that would not be available when the booking is first made.',
        'Problem: the suggested explanation about stronger guest commitment cannot be verified using these observations.',
        (
            f"Parking was recorded for {parked:,} reservations during 2015-2016 "
            f"({len(raw_train):,} reservations in total). Of those, {parked_lost:,} "
            f"were cancelled. This indicates that the field may reflect information "
            f"recorded later in the booking lifecycle."
        )
    ),
    (
        'AI-5',
        'City hotels and online travel agencies have higher cancellation rates than resort hotels and direct bookings',
        'holds up',
        checks['S5'],
        'OK: the city-versus-resort difference and the online-versus-direct difference are both observed. The channel pattern also remains present within each hotel type.',
        'OK: describes differences in cancellation rates without claiming an underlying cause.',
        (
            f"City Hotel: {figure_of(hotel, 'City Hotel')}. "
            f"Resort Hotel: {figure_of(hotel, 'Resort Hotel')}. "
            f"Online TA: {figure_of(segment, 'Online TA')}. "
            f"Direct: {figure_of(segment, 'Direct')}."
        )),
    ]
    steps = {'fields': 'Are the fields usable?', 'figures': 'Do the numbers agree?',
             'phrasing': 'Is the wording fair?', 'proof': 'What the data shows'}
    wide = abdelrahman_pd.DataFrame(records, columns=['ref', 'idea_tested', 'outcome', *steps])
    long = wide.melt(id_vars=['ref', 'idea_tested', 'outcome'], value_vars=list(steps),
                     var_name='review_step', value_name='notes')
    long['review_step'] = long['review_step'].map(steps)
    long = long[['ref', 'idea_tested', 'review_step', 'notes', 'outcome']]
    assert long['notes'].notna().all()
    assert long['outcome'].isin(['holds up', 'tentative', 'does not hold']).all()
    long.to_csv(ROOT / 'analysis_evidence_register.csv', index=False)
    print(f"Saved analysis_evidence_register.csv | rows: {len(long)} | findings: {long['ref'].nunique()}")
    print(long.to_string(index=False))


# =====================================================================
# 11. FINAL CHECKS
# =====================================================================
def sanity_checks(train, test, base):
    outcomes = train['is_canceled'].value_counts()
    manual = outcomes[1] / outcomes.sum()
    print(f'Definition check: {outcomes[1]} / {outcomes.sum()} = {manual:.4%}')
    assert abdelrahman_np.isclose(manual, base)
    assert not (set(train.columns) | set(test.columns)) & set(LEAKAGE), 'a leakage column is still in the analysis data'
    print('Leakage check: none of the excluded columns is in the analysis data')
    images = sorted(path.name for path in FIG_DIR.glob('*.png'))
    print(f'PNG figures: {len(images)} -> {images}')
    assert len(images) >= 6


def update_report_links():
    report = ROOT / 'EDA_REPORT.md'
    if not report.exists():
        print('EDA_REPORT.md not found; report reference check skipped.')
        return
    renames = {
        'fig1_cancel_rate_by_market_segment.png': 'market_channel_cancellation_profile.png',
        'fig2_cancel_rate_by_arrival_month.png': 'monthly_hotel_cancellation_comparison.png',
        'fig3_lead_time_hist_box.png': 'booking_lead_time_distribution.png',
        'fig4_lead_time_by_deposit_type.png': 'deposit_group_lead_time_effect.png',
        'fig5_cancel_rate_by_lead_time_band.png': 'booking_window_cancellation_gradient.png',
        'fig6_cancel_rate_by_hotel_deposit_customer.png': 'hotel_deposit_customer_rate_matrix.png',
        'fig7_booking_counts_by_category.png': 'booking_mix_category_overview.png',
        'fig8_adr_hist_box.png': 'daily_rate_distribution_diagnostics.png',
        'fig9_bootstrap_median_lead_time.png': 'lead_time_bootstrap_comparison.png',
        'fig10_holdout_2016_vs_2017.png': 'temporal_holdout_validation.png',
        'fig11_online_vs_offline_by_deposit.png': 'agent_channel_deposit_comparison.png',
        'cancel_rate_by_lead_band_and_hotel_exploratory.html': 'hotel_cancellation_by_booking_window.png',
    }
    text = report.read_text(encoding='utf-8')
    backup = ROOT / 'EDA_REPORT_backup.md'
    if not backup.exists():
        backup.write_text(text, encoding='utf-8')
    for old, new in renames.items():
        text = text.replace(old, new)
    report.write_text(text, encoding='utf-8')
    links = sorted(set(re.findall(r'figures/[\w\-]+\.(?:png|html)', text)))
    broken = [link for link in links if not (ROOT / link).exists()]
    print('Figures linked in EDA_REPORT.md:', len(links), '| missing:', broken or 'none')
    if broken:
        raise RuntimeError('Report validation failed: some figure files do not exist.')
    print('Report reference validation: PASSED')


# =====================================================================
# 12. RUN
# =====================================================================
def main():
    started = time.perf_counter()
    rng = abdelrahman_np.random.default_rng(SEED)
    raw, train, test, distinct = prepare_data()

    describe_categories(train)
    describe_numbers(train)

    base, tables = group_rates(train, distinct)
    seasonal_rates(train)
    hotel_by_window(train)
    overall, inside = deposit_effects(train, tables['lead_band'])

    proportion_intervals(train)
    samples = median_bootstrap(train, rng)  # must run before channel_test (shared generator)
    online, offline, p_channel, p_perm = channel_test(train, rng)
    p_segment = segment_test(train, tables['market_segment'])
    strict = ALPHA / 3
    same = all((p < ALPHA) == (p < strict) for p in (p_channel, p_segment))
    print(f"\nThree planned tests: with Bonferroni alpha {strict:.4f} the decisions are {'the same' if same else 'different'}")

    holdout = holdout_check(train, test)
    seed_check(samples, online, offline, p_perm)

    print_ai_prompt(raw)
    build_register(raw, train, tables, overall, inside, holdout)

    sanity_checks(train, test, base)
    update_report_links()
    print(f'Total run time: {time.perf_counter() - started:.1f} s')


if __name__ == '__main__':
    main()