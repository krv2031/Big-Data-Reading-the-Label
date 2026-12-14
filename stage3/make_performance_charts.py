from pathlib import Path
import argparse
import hashlib
import json
import shutil
import textwrap
import zipfile
import numpy as np
import pandas as pd
import openpyxl
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D
from pypdf import PdfReader, PdfWriter

ROOT = Path(__file__).resolve().parent
FIG = ROOT / 'figures'
DATA = ROOT / 'chart_data'
SOURCE = ROOT / 'source_data'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--workbook', type=Path)
args = parser.parse_args()
snapshot = SOURCE / 'Stage 3 Performance Testing.xlsx'
if args.workbook and args.workbook.resolve() != snapshot.resolve():
    shutil.copy2(args.workbook, snapshot)
book = openpyxl.load_workbook(snapshot, data_only=True)
formulas = openpyxl.load_workbook(snapshot, data_only=False)
ws = book['Benchmarks']
queries = ['Q01', 'Q02', 'Q03', 'Q06']
configs = ['Text + MR', 'Text + Tez', 'ORC + MR', 'ORC + Tez']
colors = ['#0072B2', '#E69F00', '#CC79A7', '#009E73']
NAVY, GRAY = '#20374D', '#5E6872'
query_names = {
    'Q01': 'Nutrient averages by NOVA',
    'Q02': 'Nutrients by category and NOVA',
    'Q03': 'Nutri-Score distribution by NOVA',
    'Q06': 'NOVA 4 A/B counts by category',
}
records, runs = [], []
for row in range(9, 25):
    query, table, engine = [ws.cell(row, col).value for col in [2, 3, 4]]
    values = [ws.cell(row, col).value for col in [5, 6, 7]]
    assert all(isinstance(v, (int, float)) and np.isfinite(v) and v > 0 for v in values)
    config = ('ORC' if table.endswith('_orc') else 'Text') + ' + ' + ('MR' if engine == 'mr' else 'Tez')
    mean = float(np.mean(values))
    assert np.isclose(mean, ws.cell(row, 8).value, rtol=0, atol=1e-9)
    assert formulas['Benchmarks'].cell(row, 8).data_type == 'f'
    record = dict(query=query, table=table, engine=engine, configuration=config,
                  source_row=row, n=3, mean_s=mean, median_s=float(np.median(values)),
                  sd_s=float(np.std(values, ddof=1)), min_s=min(values), max_s=max(values),
                  cv_pct=float(np.std(values, ddof=1) / mean * 100),
                  results_match=ws.cell(row, 10).value, notes=ws.cell(row, 11).value)
    records.append(record)
    for rep, seconds in enumerate(values, 1):
        runs.append(dict(query=query, configuration=config, repeat=rep, seconds=seconds,
                         source_cell=f'Benchmarks!{chr(68+rep)}{row}'))
d = pd.DataFrame(records)
raw = pd.DataFrame(runs)
assert len(d) == 16 and len(raw) == 48 and not d.duplicated(['query', 'configuration']).any()
assert set(d['query']) == set(queries) and set(d.configuration) == set(configs)
means = d.pivot(index='query', columns='configuration', values='mean_s').loc[queries, configs]
medians = d.pivot(index='query', columns='configuration', values='median_s').loc[queries, configs]
sd = d.pivot(index='query', columns='configuration', values='sd_s').loc[queries, configs]
speed = means.rdiv(means['Text + MR'], axis=0)
for ix, r in d.iterrows():
    value = speed.loc[r['query'], r.configuration]
    assert np.isclose(value, ws.cell(r.source_row, 9).value, rtol=0, atol=1e-9)
    d.loc[ix, 'speedup_vs_text_mr'] = value
    d.loc[ix, 'time_reduction_vs_text_mr_pct'] = (1 - 1/value)*100
totals = means.sum(axis=0)
median_totals = medians.sum(axis=0)
suite = pd.DataFrame({'configuration': configs, 'sum_of_query_means_s': totals.values,
                      'speedup_vs_text_mr': (totals.iloc[0]/totals).values,
                      'time_reduction_vs_text_mr_pct': (100*(1-totals/totals.iloc[0])).values,
                      'sum_of_query_medians_s': median_totals.values})
effects = pd.DataFrame({
    'query': queries,
    'tez_speedup_on_text': means['Text + MR']/means['Text + Tez'],
    'tez_speedup_on_orc': means['ORC + MR']/means['ORC + Tez'],
    'orc_speedup_on_mr': means['Text + MR']/means['ORC + MR'],
    'orc_speedup_on_tez': means['Text + Tez']/means['ORC + Tez'],
}).reset_index(drop=True)
raw.to_csv(DATA/'stage3_all_runs.csv', index=False)
d.to_csv(DATA/'stage3_performance_summary.csv', index=False)
suite.to_csv(DATA/'stage3_suite_summary.csv', index=False)
effects.to_csv(DATA/'stage3_engine_storage_comparisons.csv', index=False)
speed.to_csv(DATA/'stage3_speedup_matrix.csv')

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
    'axes.titlesize': 12, 'axes.titleweight': 'bold', 'axes.labelsize': 10,
    'axes.edgecolor': '#BAC3CA', 'axes.labelcolor': NAVY, 'text.color': NAVY,
    'xtick.color': GRAY, 'ytick.color': GRAY, 'axes.spines.top': False,
    'axes.spines.right': False, 'figure.facecolor': 'white', 'axes.facecolor': 'white',
    'pdf.fonttype': 42, 'ps.fonttype': 42})
captions, layout_issues = [], []
def title(fig, headline, subtitle):
    fig.text(.055, .963, headline, fontsize=20, fontweight='bold', va='top')
    fig.text(.055, .91, subtitle, fontsize=10.5, color=GRAY, va='top')
def footer(fig, note):
    fig.text(.055, .085, note, fontsize=8.5, color=GRAY, va='top')
    fig.text(.055, .025, 'Source: Stage 3 Performance Testing.xlsx | Benchmarks!B9:K24 | 48 recorded runtimes; 3 per configuration', fontsize=8, color=GRAY)
def clean(ax, axis='y'):
    ax.set_axisbelow(True)
    ax.grid(axis=axis, color='#E7EBEF', linewidth=.6)
    ax.tick_params(length=0)
def save(fig, stem, pdf, caption):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for t in fig.findobj(matplotlib.text.Text):
        if t.get_visible() and t.get_text():
            bb = t.get_window_extent(renderer)
            if bb.x0 < -1 or bb.x1 > fig.bbox.x1+1 or bb.y0 < -1 or bb.y1 > fig.bbox.y1+1:
                layout_issues.append({'figure': stem, 'text': t.get_text()})
    fig.savefig(FIG/f'{stem}.png', dpi=300)
    fig.savefig(FIG/f'{stem}.pdf')
    pdf.savefig(fig)
    captions.append({'figure': stem, 'caption': caption, 'source': 'Benchmarks!B9:K24'})
    plt.close(fig)
def paragraph(fig, y, heading, body, width=113):
    fig.text(.065, y, heading, fontsize=12, weight='bold', va='top')
    fig.text(.065, y-.037, textwrap.fill(body, width), fontsize=10.5, va='top', linespacing=1.6, color=GRAY)

stage3_pdf = ROOT/'Stage 3 Performance Analysis.pdf'
with PdfPages(stage3_pdf) as pdf:
    fig = plt.figure(figsize=(13, 8.5))
    title(fig, 'Tez delivers the largest measured performance gain',
          'Stage 3 conclusions | Four queries, four configurations, three repetitions per configuration')
    ax = fig.add_axes([.065, .59, .87, .23]); ax.axis('off')
    rows = [[q] + [f'{means.loc[q,c]:.3f}' for c in configs] + [means.loc[q].idxmin()] for q in queries]
    table = ax.table(cellText=rows, colLabels=['Query']+configs+['Lowest mean'], loc='center',
                     cellLoc='center', colWidths=[.08,.15,.15,.15,.15,.22])
    table.auto_set_font_size(False); table.set_fontsize(10); table.scale(1, 1.9)
    for (r,c), cell in table.get_celld().items():
        cell.set_edgecolor('white')
        cell.set_facecolor('#E8EDF1' if r == 0 else ('#F5F7F9' if r%2 else 'white'))
        if r == 0: cell.set_text_props(weight='bold', color=NAVY)
    fig.text(.065,.825,'Mean runtime (seconds); lower is faster', fontsize=11, weight='bold')
    paragraph(fig,.535,'1  Tez wins every engine comparison',
        'Within the same table, Tez is 4.90-8.44x faster on Text and 8.29-9.31x faster on ORC. '
        'The slowest recorded Tez run is still faster than the fastest MR run in every matching query/table comparison.')
    paragraph(fig,.405,'2  ORC is query-dependent',
        'Under Tez, ORC has the lowest mean for Q01 and Q06; Text has the lowest mean for Q02 and Q03. '
        'The Q02 difference is only 0.205 s (2.0%), with overlapping runs. Under MR, ORC is slower for three of four queries.')
    paragraph(fig,.275,'3  ORC + Tez has the lowest measured suite total',
        f'Summing the four query means gives {totals["ORC + Tez"]:.3f} s for ORC + Tez versus '
        f'{totals["Text + Tez"]:.3f} s for Text + Tez: {100*(1-totals["ORC + Tez"]/totals["Text + Tez"]):.1f}% less time. '
        'This lead is sensitive to Q01 variability; the median-based gap is only 2.8%.')
    footer(fig, 'Timing conclusions are provisional: all 16 rows still say "Not checked" for result matching.\nThese are observed rankings from three runs, not tests of statistical significance.')
    save(fig,'11_performance_conclusions',pdf,'Tez wins all same-table engine comparisons; the best table under Tez depends on the query.')

    fig, ax = plt.subplots(figsize=(13,8.5))
    fig.subplots_adjust(left=.08,right=.96,top=.77,bottom=.19)
    title(fig,'Tez runs finish much sooner across all four queries',
          'Mean runtime with sample-standard-deviation bars and all three recorded runs; lower is faster')
    x = np.arange(4); width=.19
    for j,c in enumerate(configs):
        xx=x+(j-1.5)*width
        bars=ax.bar(xx, means[c], width=width*.92, color=colors[j], label=c,
                    yerr=sd[c], capsize=3, error_kw={'elinewidth':1,'ecolor':NAVY})
        for i,q in enumerate(queries):
            vals=raw[(raw['query']==q)&(raw.configuration==c)].seconds.values
            ax.scatter(xx[i]+np.array([-.035,0,.035]), vals, s=20, c='white', edgecolors=NAVY, linewidth=.6, zorder=4)
            ax.text(xx[i], means.loc[q,c]+sd.loc[q,c]+3, f'{means.loc[q,c]:.2f}', ha='center', fontsize=9)
    ax.set_xticks(x,[f'{q}\n{query_names[q]}' for q in queries],fontsize=8.8)
    ax.set_ylim(0,125); ax.set_ylabel('Runtime (seconds)'); clean(ax)
    ax.legend(ncol=4,frameon=False,bbox_to_anchor=(.5,1.15),loc='upper center')
    footer(fig,'n = 3 per bar. Error bars show sample SD, not confidence intervals. All 48 values are retained.\nMR = MapReduce. The timing boundary (Hive query time vs client wall time) is not recorded in the workbook.')
    save(fig,'12_runtime_by_configuration',pdf,'Tez is faster than MR on both tables for every tested query; bars show means and sample SD, dots show individual runs.')

    fig, ax = plt.subplots(figsize=(13,8.5))
    fig.subplots_adjust(left=.08,right=.96,top=.78,bottom=.18)
    title(fig,'Tez provides 4.90-8.45x speedup over Text + MR',
          'Speedup = mean Text + MR runtime / mean configuration runtime, calculated separately for each query')
    for j,c in enumerate(configs):
        xx=x+(j-1.5)*width
        bars=ax.bar(xx,speed[c],width=width*.92,color=colors[j],label=c)
        ax.bar_label(bars,labels=[f'{v:.2f}x' for v in speed[c]],padding=5,fontsize=10)
    ax.axhline(1,color=GRAY,ls='--',lw=1)
    ax.text(3.52,1.08,'1x baseline',ha='right',fontsize=9,color=GRAY)
    ax.set_xticks(x,queries);ax.set_ylabel('Speedup versus Text + MR (times)');ax.set_ylim(0,10)
    clean(ax);ax.legend(ncol=4,frameon=False,bbox_to_anchor=(.5,1.15),loc='upper center')
    footer(fig,'Above 1x = faster; below 1x = slower. ORC + MR is below baseline for Q02, Q03 and Q06.\nRatios use unrounded three-run means; no precision or significance is implied by the display decimals.')
    save(fig,'13_speedup_vs_text_mr',pdf,'The strongest baseline-relative gains occur with Tez; ORC + MR underperforms Text + MR on three queries.')

    fig,(a,b)=plt.subplots(1,2,figsize=(13,8.5))
    fig.subplots_adjust(left=.08,right=.93,top=.75,bottom=.20,wspace=.32)
    title(fig,'Changing the engine helps consistently; changing the table does not',
          'Matched comparisons hold the table fixed for engine ratios, and the engine fixed for table ratios')
    for ax, cols, labels, cs, xmax in [
        (a,['tez_speedup_on_text','tez_speedup_on_orc'],['Text table','ORC table'],[colors[0],colors[3]],11),
        (b,['orc_speedup_on_mr','orc_speedup_on_tez'],['MR engine','Tez engine'],[colors[2],colors[1]],2.2)]:
        yy=np.arange(4)
        ax.axvline(1,color=GRAY,ls='--',lw=1)
        for j,(col,label,color) in enumerate(zip(cols,labels,cs)):
            y=yy+(j-.5)*.22
            ax.scatter(effects[col],y,color=color,s=65,label=label,zorder=3)
            for value, pos in zip(effects[col],y):ax.text(value+.035*xmax,pos,f'{value:.2f}x',va='center',fontsize=10)
        ax.set_yticks(yy,queries);ax.set_ylim(3.5,-.5);ax.set_xlim(0,xmax);clean(ax,'x')
        ax.legend(frameon=False,loc='lower left',bbox_to_anchor=(0,1.02))
    a.set_xlabel('MR mean / Tez mean (times)');a.set_title('Engine effect: above 1x favors Tez',loc='left',pad=52)
    b.set_xlabel('Text mean / ORC mean (times)');b.set_title('Table effect: above 1x favors ORC',loc='left',pad=52)
    footer(fig,'The ORC table also uses compression, partitioning and bucketing according to the project guide.\nThese timings compare table configurations; they do not isolate file format or prove partition pruning.')
    save(fig,'14_engine_and_table_effects',pdf,'Within-table Tez speedups range from 4.90x to 9.31x. Table comparisons favor ORC for only two queries under Tez.')

    fig,axes=plt.subplots(2,2,figsize=(13,8.5))
    fig.subplots_adjust(left=.10,right=.96,top=.78,bottom=.18,hspace=.48,wspace=.28)
    title(fig,'Q01 Text + Tez has the largest relative run-to-run variation',
          'All Tez measurements are shown below; short vertical marks show means and diamonds show medians')
    for ax,q in zip(axes.flat,queries):
        for y,c,j in [(1,'Text + Tez',1),(0,'ORC + Tez',3)]:
            vals=raw[(raw['query']==q)&(raw.configuration==c)].seconds.values
            ax.hlines(y,min(vals),max(vals),color=colors[j],lw=2)
            ax.scatter(vals,y+np.array([-.035,0,.035]),s=50,c=colors[j],zorder=3)
            ax.scatter(means.loc[q,c],y,marker='|',s=350,color=NAVY,zorder=4)
            ax.scatter(medians.loc[q,c],y,marker='D',s=30,facecolors='white',edgecolors=NAVY,zorder=5)
            for value,offset in zip(sorted(vals),[-.24,.25,-.24]):
                ax.text(value,y+offset,f'{value:.3f}',ha='center',va='center',fontsize=8)
        ax.set_yticks([0,1],['ORC + Tez','Text + Tez'],fontsize=9)
        ax.set_ylim(-.6,1.6);ax.set_xlim((7.8,30) if q=='Q01' else (7.8,14.1))
        ax.set_xticks([10,15,20,25,30] if q=='Q01' else [8,10,12,14])
        ax.set_title(q+'  |  '+query_names[q],loc='left',fontsize=10.5);ax.set_xlabel('Runtime (seconds)');clean(ax,'x')
    footer(fig,'Q01 Text + Tez: mean 17.492 s, median 12.730 s, sample SD 8.639 s, CV 49.4%. The 27.464 s run is retained.\nQ01 uses a wider x-axis. With only three repeats and no logs, the cause of the slow run cannot be determined.')
    save(fig,'15_tez_repeat_variability',pdf,'The Q01 Text + Tez 27.464-second run raises its mean; all runs remain included and medians are shown for sensitivity.')

    fig=plt.figure(figsize=(13,8.5))
    title(fig,'Interpretation, sensitivity and the remaining validation',
          'Use these results as a measured comparison of this four-query workload')
    paragraph(fig,.81,'Suite totals use the same four queries once each',
        f'Text + MR: {totals[configs[0]]:.3f} s; Text + Tez: {totals[configs[1]]:.3f} s; '
        f'ORC + MR: {totals[configs[2]]:.3f} s; ORC + Tez: {totals[configs[3]]:.3f} s. '
        f'ORC + Tez is {totals[configs[0]]/totals[configs[3]]:.2f}x faster than Text + MR '
        f'({100*(1-totals[configs[3]]/totals[configs[0]]):.1f}% less time). These totals sum query means, not a separately timed batch.')
    paragraph(fig,.64,'Q01 variability changes the strength of the suite conclusion',
        f'Summing query medians gives {median_totals[configs[1]]:.3f} s for Text + Tez and '
        f'{median_totals[configs[3]]:.3f} s for ORC + Tez, only '
        f'{100*(1-median_totals[configs[3]]/median_totals[configs[1]]):.1f}% less time. '
        'ORC + Tez remains the lowest, but its 11.7% mean-based lead is not a stable estimate of a general advantage.')
    paragraph(fig,.47,'Result equivalence and benchmark conditions are not yet documented',
        'All 16 result-match cells say "Not checked" and all run notes are blank. Confirm matching outputs, '
        'table snapshots, actual engine execution, consistent timing boundaries, warm-up/cache policy and cluster load '
        'from the original logs before presenting the comparisons as validated performance results.')
    paragraph(fig,.30,'Practical conclusion for this project',
        'Prioritize Tez. ORC + Tez is a candidate for the whole measured suite, while the fastest observed table '
        'depends on the query. Repeat Q01 Text + Tez and the close Q02 comparison under consistent conditions. '
        'Use EXPLAIN to test pruning hypotheses for Q06; timings alone do not establish why it is faster.')
    footer(fig,'Analysis uses all recorded values, arithmetic means, sample SD (n - 1), medians and ratios of means.\nThree repeats support descriptive comparisons, not claims of statistical significance or broad generalization.')
    save(fig,'16_performance_interpretation',pdf,'The mean-based suite advantage for ORC + Tez narrows with medians; result matching and benchmark metadata still need confirmation.')

pd.DataFrame(captions).to_csv(ROOT/'performance_figure_captions.csv',index=False)
assert not layout_issues, layout_issues
base=ROOT/'Stage 2 Analysis Visualizations.pdf'
combined=ROOT/'Stage 2 and 3 Analysis Visualizations.pdf'
writer=PdfWriter()
writer.append(base)
writer.append(stage3_pdf)
writer.add_metadata({'/Title':'Reading the Label: Stage 2 and Stage 3 Analysis Visualizations',
                     '/Subject':'Stage 2 analysis plus measured Hive performance comparisons'})
with combined.open('wb') as f: writer.write(f)
assert len(PdfReader(combined).pages)==len(PdfReader(base).pages)+6
validation = {'source_workbook_sha256':hashlib.sha256(snapshot.read_bytes()).hexdigest(),
              'stage2_pdf_sha256':hashlib.sha256(base.read_bytes()).hexdigest(),
              'rows':16,'recorded_runtimes':48,'repeats_per_configuration':3,
              'cached_means_and_speedups_match_recomputed_values':True,
              'result_match_status_counts':d.results_match.value_counts().to_dict(),
              'layout_issues':layout_issues,'combined_pages':15,
              'query_descriptions_source':'Benchmarks!B29:H32',
              'timing_definition':'seconds; exact measurement boundary not recorded',
              'libraries':{m.__name__:m.__version__ for m in [np,pd,matplotlib,openpyxl]}}
(ROOT/'performance_validation.json').write_text(json.dumps(validation,indent=2))
print(d[['query','configuration','mean_s','median_s','sd_s','cv_pct','speedup_vs_text_mr']].to_string(index=False))
print('\nSuite totals:\n'+suite.to_string(index=False))
print('\nMatched effects:\n'+effects.to_string(index=False))
print('\nSaved combined report:',combined)
