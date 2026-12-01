import os
import pandas as pd
from rouge_score import rouge_scorer
from bert_score import BERTScorer
import torch


GOLD_DIR = "../data/gold_summaries"
GEN_DIR = "../data/generated_summaries"


def get_text(path):
    with open(path, "r") as f:
        return f.read()

def get_ids_and_texts(gen_files):
    gold_texts = []
    gen_texts = []
    meeting_ids = []
    transcript_ids = []
    notes_ids = []
    for gen in gen_files:
        ids = gen.split(".")[0].split("_")
        meeting_ids.append(ids[0])
        transcript_ids.append(ids[1])
        if len(ids) > 2:
            notes_ids.append(ids[2])
        else:
            notes_ids.append(None)
        gen_text = get_text(os.path.join(GEN_DIR, gen))
        gen_texts.append(gen_text)
        gold_text = get_text(os.path.join(GOLD_DIR, ids[0] + ".txt"))
        gold_texts.append(gold_text)
    return meeting_ids, transcript_ids, notes_ids, gold_texts, gen_texts

def get_rouge_scores(gold, generated, metric):
    assert len(gold) == len(generated)
    r_scorer = rouge_scorer.RougeScorer([metric], use_stemmer=True)
    r_P = []
    r_R = []
    r_F = []
    for i in range(len(gold)):
        r_scores = r_scorer.score(gold[i], generated[i])
        r_P.append(r_scores[metric].precision)
        r_R.append(r_scores[metric].recall)
        r_F.append(r_scores[metric].fmeasure)
    return r_P, r_R, r_F

def get_bert_scores_and_token_counts(gold, generated, scorer):
    assert len(gold) == len(generated)
    print(scorer.hash)
    precision, recall, f1 = scorer.score(generated, gold)
    return precision, recall, f1

def get_token_count(texts, scorer):
    tok = scorer._tokenizer
    tk_count = []
    for text in texts:
        tokens = tok.encode(text.strip(),add_special_tokens=True,add_prefix_space=True,truncation=False)
        tk_count.append(len(tokens))
    return tk_count


if __name__ == "__main__":
    generated_summaries_filenames = os.listdir(GEN_DIR)
    meeting_ids, transcript_ids, notes_ids, ref_sums, gen_sums = get_ids_and_texts(generated_summaries_filenames)

    r1_precision, r1_recall, r1_f1 = get_rouge_scores(ref_sums, gen_sums, "rouge1")
    r2_precision, r2_recall, r2_f1 = get_rouge_scores(ref_sums, gen_sums, "rouge2")
    rL_precision, rL_recall, rL_f1 = get_rouge_scores(ref_sums, gen_sums, "rougeL")

    if torch.backends.mps.is_available():
        print("Using MPS")
        b_scorer = BERTScorer(lang="en", device="mps")
    else:
        b_scorer = BERTScorer(lang="en")

    b_precision, b_recall, b_f1 = get_bert_scores_and_token_counts(ref_sums, gen_sums, b_scorer)
    b_gold_tk_count = get_token_count(ref_sums, b_scorer)
    b_gen_tk_count = get_token_count(gen_sums, b_scorer)

    df = pd.DataFrame({
        "meeting_id": meeting_ids,
        "transcript_id": transcript_ids,
        "notes_id": notes_ids,
        "r1_precision": r1_precision,
        "r1_recall": r1_recall,
        "r1_f1": r1_f1,
        "r2_precision": r2_precision,
        "r2_recall": r2_recall,
        "r2_f1": r2_f1,
        "rL_precision": rL_precision,
        "rL_recall": rL_recall,
        "rL_f1": rL_f1,
        "b_precision": b_precision,
        "b_recall": b_recall,
        "b_f1": b_f1,
        "b_ref_tk_count": b_gold_tk_count,
        "b_gen_tk_count": b_gen_tk_count
    })
    df.to_csv("../analysis/scores.csv", index=False)