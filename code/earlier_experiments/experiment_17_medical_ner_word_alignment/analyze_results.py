#!/usr/bin/env python3
import argparse, collections, json
from pathlib import Path


def read(path):
    return [json.loads(x) for x in open(path, encoding='utf-8') if x.strip()]


def project(ner_by_id, alignment_rows, aligner):
    out = []
    for row in alignment_rows:
        links = collections.defaultdict(list)
        for s, t in row['alignment_links']:
            links[s].append(t)
        offsets = row['source_token_offsets']
        for model, ner_row in ner_by_id.items():
            nr = ner_row.get(row['source_id'])
            if not nr:
                continue
            for ent in nr['entities']:
                source_ids = [i for i, (a, b) in enumerate(offsets)
                              if a < ent['end_char'] and b > ent['start_char']]
                target_ids = sorted({t for s in source_ids for t in links.get(s, [])
                                     if t < len(row['target_tokens'])})
                target_phrase = ' '.join(row['target_tokens'][i] for i in target_ids)
                out.append({
                    'pair_id': row['pair_id'], 'source_id': row['source_id'],
                    'dataset': row['dataset'], 'record_id': row['record_id'],
                    'component': row['component'], 'target_language': row['target_language'],
                    'mt_model': row['mt_model'], 'source_text': row['source_text'],
                    'target_text': row['target_text'], 'ner_model': model,
                    'entity_text': ent['text'], 'entity_label': ent['label'],
                    'entity_start_char': ent['start_char'], 'entity_end_char': ent['end_char'],
                    'source_token_ids': source_ids, 'aligner': aligner,
                    'target_token_ids': target_ids, 'target_phrase': target_phrase,
                    'has_alignment': bool(target_ids),
                })
    return out


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--stanza', required=True); ap.add_argument('--scispacy', required=True)
    ap.add_argument('--simalign', required=True); ap.add_argument('--awesome', required=True)
    ap.add_argument('--out-dir', required=True); a=ap.parse_args()
    out=Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    stanza, sci = read(a.stanza), read(a.scispacy)
    ner = {
        'stanza_i2b2': {x['source_id']: x for x in stanza},
        'scispacy_bc5cdr': {x['source_id']: x for x in sci},
    }
    sim_rows, awe_rows = read(a.simalign), read(a.awesome)
    sim = project(ner, sim_rows, 'SimAlign/XLM-R')
    awe = project(ner, awe_rows, 'AWESOME-align/mBERT')
    for name, rows in [('term_projections_simalign.jsonl', sim), ('term_projections_awesome.jsonl', awe)]:
        with (out/name).open('w', encoding='utf-8') as f:
            for x in rows: f.write(json.dumps(x, ensure_ascii=False)+'\n')

    ner_summary = {}
    for model, rows in [('stanza_i2b2', stanza), ('scispacy_bc5cdr', sci)]:
        labels=collections.Counter(e['label'] for r in rows for e in r['entities'])
        by_data=collections.Counter(r['dataset'] for r in rows for _ in r['entities'])
        ner_summary[model] = {
            'records': len(rows), 'records_with_entity': sum(bool(r['entities']) for r in rows),
            'entities': sum(len(r['entities']) for r in rows), 'labels': dict(labels),
            'entities_by_dataset': dict(by_data),
        }
    alignment_summary={}
    for aligner, rows, proj in [('SimAlign/XLM-R',sim_rows,sim),('AWESOME-align/mBERT',awe_rows,awe)]:
        alignment_summary[aligner]={
            'pairs':len(rows), 'links':sum(len(r['alignment_links']) for r in rows),
            'mean_links_per_pair':round(sum(len(r['alignment_links']) for r in rows)/len(rows),2),
            'entity_projections':len(proj),
            'entities_with_target_alignment':sum(x['has_alignment'] for x in proj),
            'entity_projection_coverage':round(sum(x['has_alignment'] for x in proj)/len(proj),4) if proj else None,
        }
    key=lambda x:(x['pair_id'],x['ner_model'],x['entity_start_char'],x['entity_end_char'])
    sm={key(x):set(x['target_token_ids']) for x in sim}; am={key(x):set(x['target_token_ids']) for x in awe}
    common=set(sm)&set(am)
    exact=sum(sm[k]==am[k] for k in common)
    overlap=sum(bool(sm[k]&am[k]) for k in common if sm[k] and am[k])
    both_nonempty=sum(bool(sm[k]) and bool(am[k]) for k in common)
    comparison={
        'comparable_entity_instances':len(common), 'exact_target_index_agreement':exact,
        'exact_agreement_rate':round(exact/len(common),4) if common else None,
        'both_nonempty':both_nonempty, 'nonempty_overlap':overlap,
        'overlap_rate_when_both_nonempty':round(overlap/both_nonempty,4) if both_nonempty else None,
    }
    summary={'ner':ner_summary,'alignment':alignment_summary,'aligner_comparison':comparison,
             'method_note':'Alignment results use a deterministic 90-pair length-controlled pilot: 5 pairs per dataset × target language × MT model stratum.'}
    (out/'experiment_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__': main()
