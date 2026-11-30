"""Reflow the user's two FigJam architectures as publication-sized vector PDFs.

The original PDF exports are retained alongside these files. Components and
connector directions follow the supplied FigJam diagrams. Compact labels use
Train/Test for training/test data, Labels for predicted labels, Text + quotes
for original text and quotations, and Scores for reported classification scores.
Run from any directory: python architecture_figures.py
"""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / 'latex_source' / 'figures'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10.2,
                     'pdf.fonttype': 42, 'ps.fonttype': 42})

def canvas():
    fig = plt.figure(figsize=(3.5, 3.2))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 3.5); ax.set_ylim(0, 3.2); ax.axis('off')
    return fig, ax

def box(ax, x, y, w, h, text, storage=False):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.015,rounding_size=0.04',
        facecolor='#E9F3FA' if storage else '#EEE8F8',
        edgecolor='#377EA8' if storage else '#78569D',linewidth=.9))
    ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=10.2,linespacing=1.12)

def arrow(ax, pts, label, xy, both=False):
    from matplotlib.path import Path as MPath
    path=MPath(pts,[MPath.MOVETO]+[MPath.LINETO]*(len(pts)-1))
    ax.add_patch(FancyArrowPatch(path=path,arrowstyle='<->' if both else '->',
                               mutation_scale=9,linewidth=.85,color='#41464B'))
    ax.text(*xy,label,fontsize=10.2,ha='center',va='center',linespacing=1.05,
            bbox=dict(facecolor='white',edgecolor='none',pad=1.3))

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    fig,ax=canvas()
    box(ax,.08,2.62,1.35,.50,'Training set\n16,712 emails',True)
    box(ax,2.03,2.62,1.25,.50,'Shared test set\n3,365 emails',True)
    box(ax,.08,1.65,1.35,.55,'TF-IDF +\nlogistic regression')
    box(ax,2.03,1.65,1.25,.55,'Five local\nLLMs')
    box(ax,.08,.55,1.35,.62,'Classification\nevaluator')
    box(ax,2.03,.55,1.25,.62,'Coverage,\nclass scores,\ncommon-set F1',True)
    arrow(ax,[(.35,2.23),(.35,2.59)],'Reads train',(.88,2.40))
    arrow(ax,[(1.46,1.97),(1.74,1.97),(1.74,2.88),(2.0,2.88)],'Reads\ntest',(1.74,2.43))
    arrow(ax,[(2.48,2.23),(2.48,2.59)],'Reads\ntest',(2.95,2.4))
    arrow(ax,[(.35,1.62),(.35,1.2)],'Labels',(.85,1.4))
    arrow(ax,[(2.65,1.62),(2.65,1.37),(1.10,1.37),(1.10,1.20)],'Labels/status',(2.05,1.37))
    arrow(ax,[(1.46,.79),(2.0,.79)],'Scores',(1.74,1.02))
    arrow(ax,[(.76,.52),(.76,.23),(3.45,.23),(3.45,2.88),(3.31,2.88)],'Reads reference labels',(1.85,.23))
    fig.savefig(OUT/'architecture_benchmark.pdf'); plt.close(fig)

    fig,ax=canvas()
    box(ax,.08,2.14,1.35,.62,'Python\ninference client')
    box(ax,2.03,2.14,1.25,.62,'Local Ollama\nruntime')
    box(ax,.08,1.04,1.35,.55,'Test emails\n(test.csv)',True)
    box(ax,2.03,1.00,1.25,.65,'Quotation\nverifier\n(exact match)')
    box(ax,1.72,.08,1.57,.58,'Quotation-level\nand email-level\nmatch rates',True)
    arrow(ax,[(1.46,2.45),(2.0,2.45)],'Prompt / JSON reply',(1.75,2.99),True)
    arrow(ax,[(.35,2.11),(.35,1.62)],'Reads\noriginal text',(.87,1.77))
    arrow(ax,[(1.18,2.11),(1.18,1.97),(2.65,1.97),(2.65,1.68)],'Text + quotes',(2.12,1.97))
    arrow(ax,[(2.65,.97),(2.65,.69)],'Reports\nmatch rates',(1.89,.84))
    fig.savefig(OUT/'architecture_quotation.pdf'); plt.close(fig)

if __name__=='__main__': main()
