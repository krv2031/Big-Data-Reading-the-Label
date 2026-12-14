from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.ticker import StrMethodFormatter

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source_data"
FIGURES = ROOT / "figures"
DATA = ROOT / "chart_data"
FIGURES.mkdir(exist_ok=True)
DATA.mkdir(exist_ok=True)
COMMIT = "858018397beed82603a7df043263fcb3b740ebb7"
SNAPSHOT = "December 3, 2026"
NAVY = "#20374D"
GRAY = "#5E6872"
NOVA = ["#0072B2", "#E69F00", "#009E73", "#CC79A7"]
GRADE = ["#0072B2", "#56B4E9", "#A9AFB5", "#E69F00", "#D55E00"]
METRICS = [
    ("avg_sugar", "Sugar", "g per 100 g"),
    ("avg_salt", "Salt", "g per 100 g"),
    ("avg_saturated_fat", "Saturated fat", "g per 100 g"),
    ("avg_additives", "Additives", "count per product"),
]
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10,
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.labelsize": 10,
    "axes.edgecolor": "#BAC3CA", "axes.labelcolor": NAVY,
    "text.color": NAVY, "xtick.color": GRAY, "ytick.color": GRAY,
    "axes.spines.top": False, "axes.spines.right": False,
    "figure.facecolor": "white", "axes.facecolor": "white",
    "pdf.fonttype": 42, "ps.fonttype": 42,
})
frames = {}
for path in sorted(SOURCE.glob("*.csv")):
    # Preserve literal category strings such as 'null', and barcode leading zeros.
    frames[path.name[:2]] = pd.read_csv(path, keep_default_na=False, dtype={"code": str})

def verify():
    sizes = {"01":4,"02":366,"03":20,"04":5,"05":1,"06":200,"07":30,"08":2,"09":509,"10":292}
    for key, n in sizes.items():
        assert len(frames[key]) == n, (key, len(frames[key]))
    n = int(frames["01"].total_products.sum())
    summary = frames["05"].iloc[0]
    assert n == 277419 == int(summary.total_products)
    assert frames["04"].total_products.sum() == n
    c = frames["03"].pivot(index="nova_group", columns="nutriscore_grade", values="total_products").reindex(columns=list("ABCDE"))
    assert c.notna().all().all() and c.to_numpy().sum() == n
    np.testing.assert_array_equal(c.sum(axis=1), frames["01"].set_index("nova_group").total_products)
    assert int(c.loc[4].sum()) == int(summary.total_nova4) == 184968
    assert int(c.loc[4, ["A", "B"]].sum()) == int(summary.nova4_ab) == 26395
    assert int(c[["A", "B"]].to_numpy().sum()) == int(summary.total_ab) == 67260
    for key in ["02", "09", "10"]:
        assert frames[key].total_products.min() >= 50
    assert frames["06"].total_nova4_products.min() >= 50
    for key in ["01", "02", "04", "08", "09", "10"]:
        assert (frames[key].products_with_additive_data <= frames[key].total_products).all()
    for key in ["01", "04", "08"]:
        assert frames[key][[m[0] for m in METRICS]].apply(pd.to_numeric).notna().all().all()
    assert frames["08"].set_index("grade_group").loc["A-B","total_products"] == 26395
    assert frames["08"].set_index("grade_group").loc["D-E","total_products"] == 123268
    assert frames["07"].code.iloc[0] == "0044276044801"
    return n

TOTAL = verify()
captions = []
layout_issues = []

def title(fig, headline, subtitle):
    fig.text(.055,.963,headline,fontsize=20,fontweight="bold",ha="left",va="top",color=NAVY)
    fig.text(.055,.914,subtitle,fontsize=10.5,ha="left",va="top",color=GRAY)

def footer(fig, csv_id, note):
    source = f"Source: Stage 2 CSV {csv_id} | {SNAPSHOT} snapshot | Cleaned US-tagged Open Food Facts products"
    fig.text(.055,.085 if '\n' in note else .062,note,fontsize=8.5,ha="left",va="top",color=GRAY)
    fig.text(.055,.025,source,fontsize=8,ha="left",va="bottom",color=GRAY)

def clean(ax, horizontal=False):
    ax.set_axisbelow(True)
    ax.grid(axis="x" if horizontal else "y",color="#E7EBEF",linewidth=.6)
    ax.spines["left" if not horizontal else "bottom"].set_visible(False)
    ax.tick_params(length=0)

def save(fig, stem, pdf, caption, csv_id, table):
    # Check that actual text boxes stay inside the exported figure boundary.
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    boundary = fig.bbox
    for text in fig.findobj(matplotlib.text.Text):
        if not text.get_visible() or not text.get_text():
            continue
        bb=text.get_window_extent(renderer)
        if bb.x0 < boundary.x0-1 or bb.x1 > boundary.x1+1 or bb.y0 < boundary.y0-1 or bb.y1 > boundary.y1+1:
            layout_issues.append({"figure":stem,"text":text.get_text()})
    fig.savefig(FIGURES / f"{stem}.png",dpi=300,facecolor="white")
    fig.savefig(FIGURES / f"{stem}.pdf",facecolor="white")
    pdf.savefig(fig,facecolor="white")
    table.to_csv(DATA / f"{stem}.csv",index=False)
    captions.append({"figure":stem,"source_csv":csv_id,"caption":caption})
    plt.close(fig)

def label_bars(ax, bars, decimals=2, size=10):
    for bar in bars:
        v=bar.get_height()
        ax.annotate(f"{v:.{decimals}f}",(bar.get_x()+bar.get_width()/2,v),xytext=(0,5),
                    textcoords="offset points",ha="center",va="bottom",fontsize=size,fontweight="bold")

with PdfPages(ROOT / "Stage 2 Analysis Visualizations.pdf") as pdf:
    pdf.infodict().update(Title="Reading the Label: Stage 2 analysis visualizations",Subject="Descriptive analysis of 277,419 cleaned US-tagged products")

    # 01: NOVA means, separate units and scales.
    d=frames["01"].sort_values("nova_group")
    fig, axes=plt.subplots(2,2,figsize=(13,8.5))
    fig.subplots_adjust(left=.08,right=.96,top=.82,bottom=.15,hspace=.58,wspace=.22)
    title(fig,"Nutrient profiles differ across NOVA groups","NOVA 2 has the highest mean sugar and saturated fat; NOVA 4 has the highest mean additive count.")
    for ax,(metric,name,unit) in zip(axes.flat,METRICS):
        bars=ax.bar(range(4),d[metric],color=NOVA,width=.58)
        ax.set_xticks(range(4),[f"NOVA {g}\nn={int(n):,}" for g,n in zip(d.nova_group,d.total_products)])
        ax.set_title(name,loc="left",pad=10);ax.set_ylabel(f"Mean {unit}")
        ax.set_ylim(0,float(d[metric].max())*1.24);clean(ax);label_bars(ax,bars)
    footer(fig,"01","Panels use different scales. Additive means exclude missing values (NOVA 1-4 valid n: 29,823; 3,588; 57,021; 184,968).")
    save(fig,"01_nutrients_by_nova",pdf,"Nutrient means do not rise uniformly with processing group. NOVA 4 averages 3.72 additives per product.","01",d)

    # 02: choose comparable categories from published cells only; never fill missing cells with zero.
    d=frames["02"].copy()
    meaningful=~d.main_category.str.strip().str.lower().isin(["", "null", "unknown"])
    elig=d[meaningful].groupby("main_category").agg(published_n=("total_products","sum"),nova_groups=("nova_group","nunique")).reset_index()
    selected=elig[elig.nova_groups>=2].sort_values(["published_n","main_category"],ascending=[False,True]).head(10)
    cats=selected.main_category.tolist()
    selected.to_csv(DATA/"02_selected_categories_and_sample_sizes.csv",index=False)
    used=d[d.main_category.isin(cats)].copy()
    fig,axes=plt.subplots(2,2,figsize=(15,11))
    fig.subplots_adjust(left=.20,right=.95,top=.84,bottom=.13,hspace=.35,wspace=.9)
    title(fig,"Compare NOVA groups within the same category","Ten largest comparable categories by product count across published cells. Cell values are means.")
    cmap=plt.colormaps["Blues"].copy();cmap.set_bad("#EDEFF2")
    for ax,(metric,name,unit) in zip(axes.flat,METRICS):
        vals=used.pivot(index="main_category",columns="nova_group",values=metric).reindex(index=cats,columns=[1,2,3,4]).to_numpy(dtype=float)
        vmax=float(np.nanmax(vals))
        im=ax.imshow(np.ma.masked_invalid(vals),cmap=cmap,vmin=0,vmax=vmax,aspect="auto")
        ax.set_title(f"{name} ({unit})",loc="left",pad=10)
        ax.set_xticks(range(4),[f"NOVA {i}" for i in range(1,5)])
        labels=[f"{c.replace('-', ' ')}\n(n={int(n):,})" for c,n in zip(cats,selected.published_n)]
        ax.set_yticks(range(10),labels,fontsize=8.5);ax.tick_params(length=0)
        for (y,x),v in np.ndenumerate(vals):
            ax.text(x,y,"-" if np.isnan(v) else f"{v:.2f}",ha="center",va="center",fontsize=9,
                    color="white" if not np.isnan(v) and v>vmax*.6 else NAVY)
        for sp in ax.spines.values():sp.set_visible(False)
        cb=fig.colorbar(im,ax=ax,fraction=.045,pad=.025);cb.ax.tick_params(labelsize=8,length=0)
    footer(fig,"02","Each published category/NOVA cell has n >= 50. Gray '-' cells are unavailable, not zero. Row n sums published cells only.\nPanels have separate color scales. Additive means exclude missing values. Literal 'null' category labels are excluded from selection.")
    save(fig,"02_nutrients_within_categories",pdf,"Within-category comparisons retain missing cells and the original minimum-50-products filter. Selection uses counts, not nutrient outcomes.","02",used)

    # 03: normalize raw counts, avoiding rounded percentage accumulation.
    d=frames["03"]
    counts=d.pivot(index="nova_group",columns="nutriscore_grade",values="total_products").reindex(index=[1,2,3,4],columns=list("ABCDE"))
    pct=counts.div(counts.sum(axis=1),axis=0)*100
    fig,ax=plt.subplots(figsize=(13,8))
    fig.subplots_adjust(left=.08,right=.96,top=.80,bottom=.17)
    title(fig,"A/B grades become less common in higher NOVA groups","Grade composition within each NOVA group. Percentages are recalculated from product counts.")
    bottom=np.zeros(4)
    for grade,color in zip("ABCDE",GRADE):
        values=pct[grade].to_numpy()
        ax.bar(range(4),values,bottom=bottom,color=color,width=.62,label=grade,edgecolor="white",linewidth=.7)
        for i,v in enumerate(values):
            if v>=4:ax.text(i,bottom[i]+v/2,f"{grade}  {v:.1f}%",ha="center",va="center",fontsize=10,
                            color="white" if grade in ["A","E"] else NAVY)
        bottom+=values
    ab=pct[["A","B"]].sum(axis=1)
    for i,g in enumerate([1,2,3,4]):
        ax.text(i,104,f"A/B: {ab.loc[g]:.2f}%",ha="center",fontsize=11,fontweight="bold")
    ax.set_xticks(range(4),[f"NOVA {g}\nn={counts.loc[g].sum():,}" for g in [1,2,3,4]])
    ax.set_ylim(0,112);ax.set_yticks(range(0,101,20));ax.set_ylabel("Share within NOVA group (%)")
    clean(ax);ax.legend(title="Nutri-Score",ncol=5,loc="upper right",bbox_to_anchor=(1,1.16),frameon=False)
    footer(fig,"03","n = 277,419 products. Nutri-Score describes nutritional composition; NOVA describes processing. These are different measures.")
    out=d.copy();out["pct_recalculated"]=out.apply(lambda r:100*r.total_products/counts.loc[r.nova_group].sum(),axis=1)
    save(fig,"03_nutriscore_by_nova",pdf,"A/B grades account for 74.52% of NOVA 1 products and 14.27% of NOVA 4 products.","03",out)

    # 04: ordered grade averages.
    d=frames["04"].set_index("nutriscore_grade").loc[list("ABCDE")].reset_index()
    fig,axes=plt.subplots(2,2,figsize=(13,8.5))
    fig.subplots_adjust(left=.08,right=.96,top=.82,bottom=.15,hspace=.58,wspace=.22)
    title(fig,"Mean sugar, salt, saturated fat and additives rise from A to E","Nutrient and additive averages by Nutri-Score grade in the cleaned dataset.")
    for ax,(metric,name,unit) in zip(axes.flat,METRICS):
        bars=ax.bar(range(5),d[metric],color=GRADE,width=.6)
        ax.set_xticks(range(5),[f"{g}\nn={int(n):,}" for g,n in zip(d.nutriscore_grade,d.total_products)],fontsize=9)
        ax.set_title(name,loc="left",pad=10);ax.set_ylabel(f"Mean {unit}")
        ax.set_ylim(0,float(d[metric].max())*1.23);clean(ax);label_bars(ax,bars)
    footer(fig,"04","Panels use different scales. Additive means exclude missing values. Source CSVs contain means, not uncertainty estimates.")
    save(fig,"04_nutrients_by_nutriscore",pdf,"All four displayed mean values increase across the ordered A-E grade groups in the Stage 2 results.","04",d)

    # 05: same numerator with two explicitly different denominators.
    r=frames["05"].iloc[0]
    values=[100*r.nova4_ab/r.total_nova4,100*r.nova4_ab/r.total_ab]
    labels=["Among NOVA 4 products,\nhow many have A/B grades?","Among A/B products,\nhow many are NOVA 4?"]
    fig,axes=plt.subplots(2,1,figsize=(13,7.5))
    fig.subplots_adjust(left=.09,right=.94,top=.76,bottom=.17,hspace=.86)
    title(fig,"26,395 products are both NOVA 4 and Nutri-Score A/B","The same overlapping group answers two different questions, depending on the denominator.")
    for ax,v,label,den,color in zip(axes,values,labels,[r.total_nova4,r.total_ab],[NOVA[3],GRADE[0]]):
        ax.barh(0,100,color="#EDF0F3",height=.5)
        ax.barh(0,v,color=color,height=.5)
        ax.text(v+.9,0,f"{v:.2f}%",va="center",fontsize=17,fontweight="bold",color=color)
        ax.set_xlim(0,100);ax.set_ylim(-.55,.55);ax.set_yticks([])
        ax.set_title(label.replace('\n',' '),loc="left",pad=18)
        ax.text(1,1.10,f"26,395 / {int(den):,} products",transform=ax.transAxes,ha="right",fontsize=10)
        ax.set_xticks([0,25,50,75,100],['0%','25%','50%','75%','100%']);clean(ax,True)
        ax.spines['left'].set_visible(False)
    footer(fig,"05","Overall, 184,968 of 277,419 products are NOVA 4 (66.67%). The two percentages above must not be added together.")
    save(fig,"05_nova4_ab_overlap",pdf,"14.27% of NOVA 4 products receive A/B grades. Conversely, 39.24% of all A/B products are NOVA 4.","05",frames["05"])

    # 06: show volume and share side by side with the same categories.
    raw=frames["06"]
    meaningful=~raw.main_category.str.strip().str.lower().isin(["", "null", "unknown"])
    d=raw[meaningful].sort_values(["nova4_ab_products","main_category"],ascending=[False,True]).head(10).copy()
    fig,(a,b)=plt.subplots(1,2,figsize=(13.5,8),gridspec_kw={"width_ratios":[1.65,1]})
    fig.subplots_adjust(left=.20,right=.94,top=.79,bottom=.17,wspace=.28)
    title(fig,"Yogurts contain the most NOVA 4 products with A/B grades","Top ten categories by A/B product count within NOVA 4. Count and within-category share tell different stories.")
    y=np.arange(10)
    a.barh(y,d.nova4_ab_products,color=NOVA[3],height=.62)
    a.set_yticks(y,[c.replace('-',' ') for c in d.main_category]);a.invert_yaxis()
    a.set_xlim(0,float(d.nova4_ab_products.max())*1.23);a.set_xlabel("NOVA 4 products with A/B grades (#)")
    a.set_title("Product count",loc="left",pad=15);a.xaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'));clean(a,True)
    for yy,v in zip(y,d.nova4_ab_products):a.text(v+25,yy,f"{v:,}",va="center",fontsize=10)
    b.scatter(d.pct_nova4_with_ab,y,s=62,color=NOVA[0],zorder=3)
    b.set_yticks(y,[]);b.invert_yaxis();b.set_ylim(a.get_ylim());b.set_xlim(0,108)
    b.set_xticks([0,25,50,75,100]);b.set_xlabel("A/B share of category’s NOVA 4 products (%)")
    b.set_title("Within-category A/B share",loc="left",pad=15);clean(b,True)
    for yy,v in zip(y,d.pct_nova4_with_ab):b.text(v+2.5,yy,f"{v:.2f}%",va="center",fontsize=9)
    footer(fig,"06","Categories require at least 50 NOVA 4 products. Yogurts: 2,255 A/B out of 3,824 NOVA 4 products.\nLiteral 'null' category labels are excluded from selection. Full denominators are retained in the accompanying chart-data CSV.")
    save(fig,"06_nova4_ab_categories",pdf,"Yogurts lead in A/B count (2,255), while canned common beans have the highest A/B share among these ten displayed categories (79.90%).","06",d)

    # 08: A/B versus D/E within the processing group.
    d=frames["08"].set_index("grade_group").loc[["A-B","D-E"]].reset_index()
    fig,axes=plt.subplots(2,2,figsize=(13,8.5))
    fig.subplots_adjust(left=.08,right=.96,top=.82,bottom=.15,hspace=.56,wspace=.22)
    title(fig,"Within NOVA 4, A/B products have lower mean nutrient values","Comparison with D/E products for sugar, salt, saturated fat and additive count. Grade C is excluded.")
    for ax,(metric,name,unit) in zip(axes.flat,METRICS):
        bars=ax.bar([0,1],d[metric],color=[GRADE[0],GRADE[4]],width=.52)
        ax.set_xticks([0,1],[f"A/B\nn={int(d.total_products.iloc[0]):,}",f"D/E\nn={int(d.total_products.iloc[1]):,}"])
        ax.set_title(name,loc="left",pad=10);ax.set_ylabel(f"Mean {unit}")
        ax.set_ylim(0,float(d[metric].max())*1.23);clean(ax);label_bars(ax,bars)
    footer(fig,"08","Panels use different scales. Additive data are available for every product in these two groups. Additive count does not measure health risk.")
    save(fig,"08_nova4_ab_vs_de",pdf,"Within NOVA 4, A/B products average 3.69 g sugar per 100 g versus 24.34 g for D/E products; mean additive counts are 2.37 versus 4.14.","08",d)

    # 09 / 10: descriptive rankings; explicit ties, denominators and same scale.
    for csv_id,key,subject in [("09","brand","brands"),("10","main_category","categories")]:
        full=frames[csv_id]
        high=full.sort_values(["pct_ab","total_products",key],ascending=[False,False,True]).head(10).copy()
        low=full.sort_values(["pct_ab","total_products",key],ascending=[True,False,True]).head(10).copy()
        fig,axes=plt.subplots(1,2,figsize=(15,8.8))
        fig.subplots_adjust(left=.22,right=.95,top=.79,bottom=.19,wspace=1.05)
        title(fig,f"A/B-grade shares vary across {subject}",f"Ten highest and ten lowest shares among {len(full):,} eligible {subject}. Every group has at least 50 products.")
        for ax,d,heading,color in zip(axes,[high,low],["Highest A/B shares","Lowest A/B shares"],[GRADE[0],GRADE[4]]):
            y=np.arange(len(d));ax.barh(y,d.pct_ab,color=color,height=.57)
            ax.scatter(d.pct_ab,y,color=color,s=18,zorder=3)
            labels=[]
            for name,n in zip(d[key],d.total_products):
                readable=name.replace('-',' ') if key=='main_category' else name
                labels.append(f"{readable}\n(n={int(n):,})")
            ax.set_yticks(y,labels,fontsize=9);ax.invert_yaxis()
            ax.set_xlim(0,118);ax.set_xticks([0,25,50,75,100]);ax.set_xlabel("Nutri-Score A/B share (%)")
            ax.set_title(heading,loc="left",pad=18);clean(ax,True)
            for yy,v in zip(y,d.pct_ab):ax.text(v+2,yy,f"{v:.2f}%",va="center",fontsize=9)
        zero_count=int((full.pct_ab==0).sum())
        footer(fig,csv_id,f"Ties: product count descending, then name alphabetically. {zero_count} {subject} have 0% A/B; ten are shown.\nRanks reflect database records and product mix, not overall healthfulness. Unknown names are excluded by the Stage 2 ranking query.")
        high["display_panel"]="Highest A/B shares";low["display_panel"]="Lowest A/B shares"
        save(fig,f"{csv_id}_{subject}_ab_rankings",pdf,f"Highest and lowest A/B-grade shares among {len(full)} {subject} with at least 50 products. Ties are resolved by count then name; rankings are descriptive, not overall health assessments.",csv_id,pd.concat([high,low],ignore_index=True))

pd.DataFrame(captions).to_csv(ROOT/"figure_captions.csv",index=False)
manifest={
    "source_commit":COMMIT,"dataset_snapshot":SNAPSHOT,"cleaned_us_products":TOTAL,
    "generated_at_utc":datetime.now(timezone.utc).isoformat(),
    "source_sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(SOURCE.glob('*.csv'))},
    "source_rows":{key:len(value) for key,value in frames.items()},
    "checks":"Counts reconcile across CSVs 01, 03, 04, 05, 08; minimum sample thresholds and barcode text verified.",
    "layout_outside_figure":layout_issues,
    "libraries":{"pandas":pd.__version__,"numpy":np.__version__,"matplotlib":matplotlib.__version__},
}
(ROOT/"validation.json").write_text(json.dumps(manifest,indent=2))
(ROOT/"requirements.txt").write_text('\n'.join(f'{k}=={v}' for k,v in manifest['libraries'].items())+'\n')
assert not layout_issues, layout_issues
print(f"Created {len(captions)} figures, the combined PDF, captions, chart data and validation record.")
