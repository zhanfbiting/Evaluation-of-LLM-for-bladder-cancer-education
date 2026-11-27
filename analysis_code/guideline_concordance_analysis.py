"""Guideline-related score analysis.

Input: the DataFrame returned by data_processing.load_guideline_scores(),
joining Table S2's Guideline_scores worksheet with Table S1's question metadata.
Output: DataFrames of response scores, summaries, paired comparisons,
Friedman tests, and agreement statistics. File reading/writing is left to
the caller; this module contains no filesystem paths.
"""
from itertools import combinations
import warnings
import numpy as np
import pandas as pd
from scipy import stats

MODELS = ['DeepSeek', 'Doubao', 'Yuanbao']

DOMAINS = ['accuracy', 'completeness', 'safety boundary', 'individualization', 'evidence/timeliness']

DOMAIN_LABELS = ['Clinical accuracy','Completeness','Safety boundary','Individualization/applicability','Evidence source/timeliness']

OUTCOMES = {'clinical_content_subtotal':'clinical_content_subtotal_0_8', 'full_composite_0_10':'full_composite_0_10', 'evidence_source_timeliness':'evidence_source_timeliness_0_2'}

def level(v):
    return 'High concordance' if v >= 7 else 'Partial concordance' if v >= 5 else 'Low concordance'

def category(v):
    return 2 if v >= 7 else 1 if v >= 5 else 0

def calculate_scores(scores):
    s=scores.copy()
    assert len(s)==60 and not s.duplicated(['Model','Question ID']).any()
    assert set(s['Model'])==set(MODELS)
    assert all(set(g['Question ID'])=={f'Q{i}' for i in range(1,21)} for _,g in s.groupby('Model'))
    for rater in (1,2):
        cols=[f'Rater {rater} {d}' for d in DOMAINS]
        assert s[cols].notna().all().all() and s[cols].isin([0,1,2]).all().all()
        s[f'Rater {rater} total']=s[cols].sum(axis=1)
        s[f'Rater {rater} clinical subtotal']=s[cols[:4]].sum(axis=1)
        s[f'Rater {rater} level']=s[f'Rater {rater} total'].map(level)
    for d in DOMAINS:s[f'Mean {d}']=s[[f'Rater 1 {d}',f'Rater 2 {d}']].mean(axis=1)
    s['Mean total']=s[['Rater 1 total','Rater 2 total']].mean(axis=1)
    s['Mean level']=s['Mean total'].map(level)
    s['clinical_content_subtotal']=s[[f'Mean {d}' for d in DOMAINS[:4]]].sum(axis=1)
    s['full_composite_0_10']=s['Mean total']
    s['evidence_source_timeliness']=s['Mean evidence/timeliness']
    assert np.allclose(s['full_composite_0_10'],s['clinical_content_subtotal']+s['evidence_source_timeliness'])
    return s

def kappa(a,b,quadratic=True):
    a=np.asarray(a,dtype=int);b=np.asarray(b,dtype=int);cats=np.unique(np.r_[a,b]);n=len(a)
    if len(cats)<2:return np.nan
    observed=np.array([[((a==x)&(b==y)).sum() for y in cats] for x in cats],dtype=float)/n
    expected=np.outer([(a==x).mean() for x in cats],[(b==x).mean() for x in cats])
    weights=(cats[:,None]-cats[None,:])**2 if quadratic else (cats[:,None]!=cats[None,:]).astype(float)
    denom=np.sum(weights*expected)
    return 1-np.sum(weights*observed)/denom if denom else np.nan

def icc2_ci(values):
    """ICC(2,1) and its specific Shrout-Fleiss F-based 95% CI.

    Balanced two-way ANOVA, no missing ratings. Includes the rater mean square
    in the confidence interval; an ICC1/ICC3 CI must not be substituted.
    """
    y=np.asarray(values,dtype=float);n,k=y.shape;grand=y.mean();row=y.mean(axis=1);col=y.mean(axis=0)
    msb=k*np.sum((row-grand)**2)/(n-1);msj=n*np.sum((col-grand)**2)/(k-1)
    mse=np.sum((y-row[:,None]-col[None,:]+grand)**2)/((n-1)*(k-1))
    icc=(msb-mse)/(msb+(k-1)*mse+k*(msj-mse)/n);fj=msj/mse
    a=n*(1+(k-1)*icc)-k*icc
    v=((n-1)*(k-1)*(k*icc*fj+a)**2)/((n-1)*k*k*icc*icc*fj*fj+a*a)
    fu=stats.f.ppf(.975,n-1,v);fl=stats.f.ppf(.975,v,n-1)
    low=n*(msb-fu*mse)/(fu*(k*msj+(k*n-k-n)*mse)+n*msb)
    high=n*(fl*msb-mse)/(k*msj+(k*n-k-n)*mse+n*fl*msb)
    return float(icc),float(low),float(high)

def agreement_table(s):
    rows=[]
    for label,cols in [('Full descriptive composite',['Rater 1 total','Rater 2 total']),('Clinical-content subtotal',['Rater 1 clinical subtotal','Rater 2 clinical subtotal'])]:
        value,lo,hi=icc2_ci(s[cols])
        rows.append(dict(item=label,statistic='ICC(2,1), absolute agreement',value=value,ci_lower=lo,ci_upper=hi,observed_agreement=float((s[cols[0]]==s[cols[1]]).mean())))
    a=s['Rater 1 total'].map(category);b=s['Rater 2 total'].map(category)
    for weighted in (True,False):
        rows.append(dict(item='Full-composite category',statistic='Quadratic weighted kappa' if weighted else 'Unweighted Cohen kappa',value=kappa(a,b,weighted),ci_lower=np.nan,ci_upper=np.nan,observed_agreement=float((a==b).mean())))
    for domain,label in zip(DOMAINS,DOMAIN_LABELS):
        a=s[f'Rater 1 {domain}'];b=s[f'Rater 2 {domain}']
        rows.append(dict(item=label,statistic='Quadratic weighted kappa',value=kappa(a,b),ci_lower=np.nan,ci_upper=np.nan,observed_agreement=float((a==b).mean())))
    return pd.DataFrame(rows)

def comparisons(s):
    omnibus=[];pairwise=[]
    for col,label in OUTCOMES.items():
        wide=s.pivot(index='Question ID',columns='Model',values=col).reindex(columns=MODELS)
        if np.all(wide.to_numpy()==wide.to_numpy()[:,[0]]):chi,p=0.,1.
        else:chi,p=stats.friedmanchisquare(*(wide[m].to_numpy() for m in MODELS))
        omnibus.append(dict(outcome=label,n_questions=20,statistic=chi,df=2,p_value=p,kendalls_w=chi/40))
        for a,b in combinations(MODELS,2):
            dif=wide[a].to_numpy()-wide[b].to_numpy()
            if np.all(dif==0):w,p=0.,1.;method='All paired differences zero'
            else:
                # Equivalent to the established SciPy auto choice for n=20.
                method='approx' if np.any(dif==0) else 'exact'
                with warnings.catch_warnings():
                    warnings.filterwarnings('ignore',message='Sample size too small for normal approximation')
                    w,p=stats.wilcoxon(wide[a],wide[b],alternative='two-sided',zero_method='wilcox',correction=False,method=method)
            pairwise.append(dict(outcome=label,model_a=a,model_b=b,n_pairs=20,statistic=w,p_value=p,p_value_bonferroni=min(p*3,1.),method=method))
    return pd.DataFrame(omnibus),pd.DataFrame(pairwise)

def model_summary(s):
    rows=[]
    for m in MODELS:
        g=s[s.Model.eq(m)];r={'Model':m,'n':len(g)}
        for c,prefix in [('clinical_content_subtotal','clinical_content'),('full_composite_0_10','full_composite'),('evidence_source_timeliness','evidence_source_timeliness')]+[(f'Mean {d}',d.replace(' ','_').replace('/','_')) for d in DOMAINS[:4]]:
            r[prefix+'_mean']=g[c].mean();r[prefix+'_sd']=g[c].std(ddof=1)
        for name in ['High','Partial','Low']:r[name.lower()+'_concordance']=int(g['Mean level'].eq(name+' concordance').sum())
        for val in (0,1,2):r[f'evidence_score_{val}_n']=int(g.evidence_source_timeliness.eq(val).sum())
        rows.append(r)
    return pd.DataFrame(rows)

def question_summary(s):
    rows=[]
    for q in range(1,21):
        g=s[s['Question ID'].eq(f'Q{q}')];r={'Question ID':f'Q{q}','Original Chinese question':g.iloc[0]['Original Chinese question'],'English translation':g.iloc[0]['English translation']}
        for col in OUTCOMES:r[col+'_mean']=g[col].mean();r[col+'_sd']=g[col].std(ddof=1)
        r['Minimum composite']=g['Mean total'].min();r['Maximum composite']=g['Mean total'].max()
        r['Composite scores by model']='; '.join(f'{m}={g[g.Model.eq(m)]["Mean total"].iloc[0]:g}' for m in MODELS)
        rows.append(r)
    return pd.DataFrame(rows)

def analyze(scores):
    """Return the analyses for the three products paired across 20 questions."""
    scores = calculate_scores(scores)
    friedman, pairwise = comparisons(scores)
    return {
        "response_level": scores,
        "model_summary": model_summary(scores),
        "question_summary": question_summary(scores),
        "friedman": friedman,
        "pairwise": pairwise,
        "agreement": agreement_table(scores),
    }


def nursing_summary(s, quality_scores, question_map, risk_labels, risk_weights):
    score = quality_scores.copy()
    qmap = question_map.copy()
    labels = risk_labels.copy()
    weights = risk_weights.copy()
    score=score.merge(qmap[['question_id','paper_question_id']],on='question_id',validate='many_to_one')
    risk=labels[labels.label_type.eq('risk')].drop_duplicates(['model_under_evaluation','question_id','label'])
    risk=risk.merge(weights[['label','weight']],on='label',validate='many_to_one');assert risk.weight.notna().all()
    risk=risk.groupby(['model_under_evaluation','question_id'],as_index=False).weight.sum().rename(columns={'weight':'WRS'})
    score=score.merge(risk,on=['model_under_evaluation','question_id'],validate='one_to_one');score['Question ID']='Q'+score.paper_question_id.astype(str)
    score=score.merge(s[['Model','Question ID','English translation']+list(OUTCOMES)],left_on=['model_label','Question ID'],right_on=['Model','Question ID'],validate='one_to_one');assert len(score)==60
    score['Comparison group']=score.paper_question_id.map(lambda q:'Nursing-sensitive' if q in {10,16,17,19,20} else 'Treatment-decision' if q in {11,12,13,14,15} else 'Other')
    score=score[score['Comparison group'].ne('Other')];rows=[]
    for group,g in score.groupby('Comparison group'):
        row={'Comparison group':group,'Responses':len(g),'Questions':g.paper_question_id.nunique()}
        for col,name in [('total','mDISCERN'),('clinical_content_subtotal','Clinical_content_subtotal'),('full_composite_0_10','Full_composite'),('evidence_source_timeliness','Evidence_source_timeliness'),('WRS','WRS')]:row[name+'_mean']=g[col].mean();row[name+'_SD']=g[col].std(ddof=1)
        rows.append(row)
    q=score.groupby(['Comparison group','paper_question_id','English translation'],as_index=False)[['total']+list(OUTCOMES)+['WRS']].mean()
    q=q.rename(columns={'total':'mDISCERN_mean',**{c:c+'_mean' for c in OUTCOMES},'WRS':'WRS_mean'})
    return pd.DataFrame(rows),q,score[['Comparison group','Model','Question ID','total']+list(OUTCOMES)+['WRS']]
