#!/usr/bin/env python3
"""Inspeciona CSVs de notas e feedbacks exportados pelo DesPhila."""

import argparse
import csv
import os
import re
import statistics
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime

HUMAN_KINDS = {"Feedback da tarefa", "Feedback do diário", "Comentário no PDF"}
MONTHS = {
    "jan": 1, "jan.": 1, "janeiro": 1,
    "fev": 2, "fev.": 2, "fevereiro": 2,
    "mar": 3, "mar.": 3, "março": 3, "marco": 3,
    "abr": 4, "abr.": 4, "abril": 4,
    "mai": 5, "mai.": 5, "maio": 5,
    "jun": 6, "jun.": 6, "junho": 6,
    "jul": 7, "jul.": 7, "julho": 7,
    "ago": 8, "ago.": 8, "agosto": 8,
    "set": 9, "set.": 9, "setembro": 9,
    "out": 10, "out.": 10, "outubro": 10,
    "nov": 11, "nov.": 11, "novembro": 11,
    "dez": 12, "dez.": 12, "dezembro": 12,
}

IMPROV_RE = re.compile(
    r"(?i)(sugir|sugest|melhor|aprimor|aprofund|atenção|cuidado|recomendo|"
    r"vale |poderia|faltou|falta |evit|ajust|ponto[s]? de melhoria|ponto[s]? a |"
    r"desafio|próximo|próxima|revis|enriquec|explorar mais|aprofundar)"
)
PTPT_RE = re.compile(r"\b(utentes?|tenciona|constrangimentos?|gerir a|delineou)\b", re.I)
HYPER_RE = re.compile(r"\b(impecável|irretocável|formidável|brilhante|brilhantemente|magistral|excepcional)\b", re.I)
STUDENT_VOICE_RE = re.compile(
    r"(?i)\b(eu,?\s+como residente|a experiência escolhida envolve|como interna de medicina)\b"
)
SIGN_OFFS = {"abraço", "abraços", "abs", "att", "parabéns", "obrigado", "obrigada"}


def norm(text):
    return "".join(c for c in unicodedata.normalize("NFKD", (text or "").lower()) if not unicodedata.combining(c))


def parse_pt_date(value):
    m = re.search(r"(\d{1,2})\s+(?:de\s+)?([a-zç\.]+)\s+(?:de\s+)?(\d{4}),?\s+(\d{2}):(\d{2})", (value or "").lower())
    if not m:
        return None
    month = MONTHS.get(m.group(2))
    if not month:
        return None
    try:
        return datetime(int(m.group(3)), month, int(m.group(1)), int(m.group(4)), int(m.group(5)))
    except ValueError:
        return None


def trigrams(text):
    words = re.findall(r"\w+", (text or "").lower())
    if len(words) < 3:
        return set(words)
    return {tuple(words[i:i + 3]) for i in range(len(words) - 2)}


def pairwise_sim(texts):
    if len(texts) < 2:
        return 0.0, 0.0
    sets = [trigrams(t) for t in texts]
    max_sims = []
    for i in range(len(sets)):
        best = 0.0
        for j in range(len(sets)):
            if i == j:
                continue
            union = sets[i] | sets[j]
            sim = len(sets[i] & sets[j]) / len(union) if union else 0.0
            if sim > best:
                best = sim
        max_sims.append(best)
    return round(statistics.mean(max_sims), 3), round(max(max_sims), 3)


def content_blocks(fb):
    return [b.strip() for b in re.split(r"\n+", fb.strip()) if len(b.strip().split()) >= 4]


def parse_grade(value):
    try:
        return float((value or "").strip().replace(",", "."))
    except ValueError:
        return None


def inspect_csv(path, samples_out=None):
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter=";"))

    cursos = sorted(set(r.get("Curso", "").strip() for r in rows if r.get("Curso", "").strip()))
    turmas = sorted(set(r.get("Turma", "").strip() for r in rows if r.get("Turma", "").strip()))
    starts = sorted(set(r.get("Início da coleta (UTC)", "").strip() for r in rows if r.get("Início da coleta (UTC)", "").strip()))

    print(f"================ {os.path.basename(path)} ================")
    print(f"Curso(s): {', '.join(cursos) or 'n/a'} | Linhas: {len(rows)} | Turmas ({len(turmas)}): {', '.join(turmas)}")
    print(f"Início da coleta (UTC): {', '.join(starts) or 'n/a'}")

    # 1. Integrity & activity coverage
    print("\n--- Cobertura por atividade e tipo de registro ---")
    by_act = defaultdict(list)
    for r in rows:
        by_act[(r["ID atividade"], r["Atividade"], r["Tipo de registro"])].append(r)

    pending_acts = []
    for (aid, act, tipo), lst in sorted(by_act.items()):
        non_empty = [r["Feedback"].strip() for r in lst if r["Feedback"].strip()]
        if tipo == "Pendência de coleta":
            obs = Counter(r["Cobertura / observações"].strip() for r in lst)
            real_obs = {k: v for k, v in obs.items() if k != "Questionário sem questões publicadas"}
            if real_obs:
                pending_acts.append((aid, act, sum(real_obs.values()), real_obs))
        print(f"  [{aid}] {act} | {tipo}: total={len(lst)}, com_feedback={len(non_empty)}, unicos={len(set(non_empty))}")

    incomplete_details = sum(1 for r in rows if "leitura pendente" in (r.get("Cobertura / observações") or "").lower())
    if pending_acts or incomplete_details:
        print("\n[ALERTA DE COLETA INCOMPLETA]")
        for aid, act, cnt, obs in pending_acts:
            print(f"  Pendência de coleta: [{aid}] {act} (x{cnt}) -> {obs}")
        if incomplete_details:
            print(f"  Detalhes com leitura pendente: {incomplete_details}")

    # 2. Isolate human-written feedbacks
    human = [r for r in rows if r.get("Tipo de registro") in HUMAN_KINDS]
    human_with_fb = [r for r in human if r["Feedback"].strip()]
    print(f"\n--- Feedbacks escritos por facilitadores ---")
    print(f"Total de registros humanos: {len(human)} | Com texto: {len(human_with_fb)} | Sem texto: {len(human) - len(human_with_fb)}")
    if not human_with_fb:
        print("Nenhum feedback humano encontrado neste arquivo.")
        return

    # Only include activities that actually have at least 1 human feedback (skip unused recovery tasks)
    active_human_aids = sorted({r["ID atividade"] for r in human_with_fb})
    active_human = [r for r in human if r["ID atividade"] in active_human_aids]
    print("Atividades com feedbacks humanos:", ", ".join(
        f"[{aid}] {next(r['Atividade'] for r in active_human if r['ID atividade'] == aid)}"
        for aid in active_human_aids
    ))

    # 3. Per-turma metrics (combined across active human activities)
    print("\n--- Métricas por turma (atividades humanas com feedback) ---")
    by_turma = defaultdict(list)
    for r in active_human:
        by_turma[r["Turma"]].append(r)

    for turma in sorted(by_turma):
        tr = by_turma[turma]
        wfb = [r for r in tr if r["Feedback"].strip()]
        nfb = [r for r in tr if not r["Feedback"].strip()]
        if not wfb:
            print(f"  {turma}: 0/{len(tr)} com feedback")
            continue
        texts = [r["Feedback"].strip() for r in wfb]
        words = [len(t.split()) for t in texts]
        blocks_list = [content_blocks(t) for t in texts]
        multi = sum(1 for b in blocks_list if len(b) >= 2)
        max_blk = [max((len(p.split()) for p in b), default=len(t.split())) for b, t in zip(blocks_list, texts)]
        sent_lens = []
        for t in texts:
            sents = [s.strip() for s in re.split(r"[.!?]+", t) if len(s.strip().split()) >= 3]
            if sents:
                sent_lens.append(statistics.mean(len(s.split()) for s in sents))
        named = 0
        for r in wfb:
            fn = norm(r["Aluno"].strip().split()[0]) if r["Aluno"].strip() else ""
            if len(fn) >= 3 and fn in norm(r["Feedback"][:120]):
                named += 1
        qs = sum(1 for t in texts if "?" in t)
        improv = sum(1 for t in texts if IMPROV_RE.search(t))
        ptpt = sum(1 for t in texts if PTPT_RE.search(t))
        hyper = sum(1 for t in texts if HYPER_RE.search(t))
        # Per-activity mean similarity so cross-activity doesn't dilute
        sims = []
        for aid in active_human_aids:
            at = [r["Feedback"].strip() for r in wfb if r["ID atividade"] == aid]
            if len(at) >= 2:
                sims.append(pairwise_sim(at)[0])
        sim_avg = round(statistics.mean(sims), 3) if sims else 0.0
        grades = [g for g in (parse_grade(r["Nota atividade"]) for r in tr) if g is not None]
        g_str = f"{min(grades):.0f}-{max(grades):.0f} (med {statistics.median(grades):.0f})" if grades else "n/a"

        # Chronological split
        dated = sorted([(d, r) for r in wfb if (d := parse_pt_date(r["Data avaliação"]))], key=lambda x: x[0])
        evo = ""
        if len(dated) >= 6:
            mid = len(dated) // 2
            w_early = int(statistics.median(len(r["Feedback"].split()) for _, r in dated[:mid]))
            w_late = int(statistics.median(len(r["Feedback"].split()) for _, r in dated[mid:]))
            m_early = round(100 * sum(1 for _, r in dated[:mid] if len(content_blocks(r["Feedback"])) >= 2) / mid)
            m_late = round(100 * sum(1 for _, r in dated[mid:] if len(content_blocks(r["Feedback"])) >= 2) / (len(dated) - mid))
            evo = f" | evol(w:{w_early}->{w_late}, multi:{m_early}%->{m_late}%)"

        print(
            f"  {turma}: fb={len(wfb)}/{len(tr)} (falt={len(nfb)}) | pal_med={int(statistics.median(words))} "
            f"| multi={round(100*multi/len(wfb))}% | max_bloco_med={int(statistics.median(max_blk))}p "
            f"| frase_med={round(statistics.median(sent_lens),1) if sent_lens else 0}p | nome={round(100*named/len(wfb))}% "
            f"| perg={round(100*qs/len(wfb))}% | aprim={round(100*improv/len(wfb))}% | sim={sim_avg} "
            f"| ptpt={ptpt} hiper={hyper} | notas={g_str}{evo}"
        )

    # 4. Operational anomalies
    print("\n--- Anomalias operacionais ---")
    # Missing feedbacks
    missing = [r for r in active_human if not r["Feedback"].strip()]
    if missing:
        print(f"  Sem feedback ({len(missing)}):")
        for r in missing:
            print(f"    {r['Turma']} | [{r['ID atividade']}] | {r['Aluno']} | Nota={r['Nota atividade']!r} | Sit={r['Situação']!r}")

    # Name mismatch in greeting
    turma_firstnames = defaultdict(set)
    for r in active_human:
        parts = r["Aluno"].strip().split()
        if parts and len(norm(parts[0])) >= 4:
            turma_firstnames[r["Turma"]].add(norm(parts[0]))

    mismatches = []
    for r in human_with_fb:
        if r["ID atividade"] not in active_human_aids:
            continue
        stu_parts = {norm(p) for p in r["Aluno"].split() if len(p) >= 3}
        head = norm(r["Feedback"].strip()[:80])
        m = re.match(
            r"^(?:ola,?\s+|oi,?\s+|prezad[oa]\s+|car[oa]\s+|muito bom,?\s+|"
            r"excelente reflexao,?\s+|otima reflexao,?\s+|parabens pela atividade,?\s+|"
            r"obrigad[oa][^,]*,\s+)?([a-z]{4,})(?:,|!|\.)",
            head,
        )
        if m and m.group(1) in turma_firstnames[r["Turma"]] and m.group(1) not in stu_parts:
            mismatches.append((r["Turma"], r["ID atividade"], r["Aluno"], m.group(1), r["Feedback"].strip()[:90]))
    if mismatches:
        print(f"  Possível nome trocado na saudação ({len(mismatches)}):")
        for item in mismatches:
            print(f"    {item[0]} | [{item[1]}] | Aluno={item[2]} | Saudação={item[3]!r} | {item[4]!r}")

    # Student text pasted as feedback
    pasted = [r for r in human_with_fb if STUDENT_VOICE_RE.search(r["Feedback"])]
    if pasted:
        print(f"  Possível texto do próprio aluno colado como feedback ({len(pasted)}):")
        for r in pasted:
            print(f"    {r['Turma']} | [{r['ID atividade']}] | {r['Aluno']} | words={len(r['Feedback'].split())} | {r['Feedback'].strip()[:110]!r}")

    # Truncated endings
    truncated = []
    for r in human_with_fb:
        fb = r["Feedback"].strip()
        last = fb.splitlines()[-1].strip()
        if len(last) > 20 and not re.search(r'[.!?\"”\)]$', last) and norm(last) not in SIGN_OFFS:
            truncated.append((r["Turma"], r["ID atividade"], r["Aluno"], last[-75:]))
    if truncated:
        print(f"  Possíveis feedbacks cortados no final ({len(truncated)}):")
        for item in truncated:
            print(f"    {item[0]} | [{item[1]}] | {item[2]} | ...{item[3]!r}")

    # Near-duplicates (>= 0.50 Jaccard)
    print("  Pares duplicados ou quase idênticos (Jaccard >= 0,50 por turma/atividade):")
    by_ta = defaultdict(list)
    for r in human_with_fb:
        if r["ID atividade"] in active_human_aids:
            by_ta[(r["Turma"], r["ID atividade"])].append(r)
    any_dup = False
    for (turma, aid), lst in sorted(by_ta.items()):
        sets = [trigrams(r["Feedback"]) for r in lst]
        pairs = []
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                u = sets[i] | sets[j]
                sim = len(sets[i] & sets[j]) / len(u) if u else 0.0
                if sim >= 0.50:
                    pairs.append((sim, lst[i]["Aluno"], lst[j]["Aluno"]))
        if pairs:
            any_dup = True
            pairs.sort(reverse=True)
            top = ", ".join(f"{a} <-> {b} ({s:.2f})" for s, a, b in pairs[:3])
            print(f"    {turma} | [{aid}]: {len(pairs)} pares (ex.: {top})")
    if not any_dup:
        print("    Nenhum par >= 0,50 encontrado.")

    # 5. Export verbatim samples for qualitative reading
    if samples_out:
        with open(samples_out, "a", encoding="utf-8") as out:
            out.write(f"\n################ {os.path.basename(path)} ({', '.join(cursos)}) ################\n")
            for turma in sorted(by_turma):
                out.write(f"\n==================== {turma} ====================\n")
                for aid in active_human_aids:
                    sub = [r for r in by_turma[turma] if r["ID atividade"] == aid and r["Feedback"].strip()]
                    if not sub:
                        continue
                    sub.sort(key=lambda r: len(r["Feedback"].strip()))
                    act_name = sub[0]["Atividade"]
                    out.write(f"\n--- {turma} | [{aid}] {act_name} (n={len(sub)}) ---\n")
                    idxs = sorted({0, len(sub) // 3, (2 * len(sub)) // 3, len(sub) - 1})
                    for idx in idxs:
                        r = sub[idx]
                        out.write(
                            f"\n[idx={idx} | Aluno={r['Aluno']} | Nota={r['Nota atividade']}/{r['Máximo atividade']} "
                            f"| Data={r['Data avaliação']} | Palavras={len(r['Feedback'].split())}]\n"
                        )
                        out.write(r["Feedback"].strip() + "\n")


def main():
    parser = argparse.ArgumentParser(description="Inspeciona CSVs de notas e feedbacks do DesPhila.")
    parser.add_argument("csv_files", nargs="+", help="Caminho(s) para o(s) CSV(s) exportado(s) pelo DesPhila.")
    parser.add_argument("--samples", help="Arquivo de saída para gravar amostras literais por turma e atividade.")
    args = parser.parse_args()

    if args.samples:
        os.makedirs(os.path.dirname(os.path.abspath(args.samples)), exist_ok=True)
        with open(args.samples, "w", encoding="utf-8") as f:
            f.write("")

    for path in args.csv_files:
        if not os.path.isfile(path):
            print(f"Arquivo não encontrado: {path}", file=sys.stderr)
            sys.exit(1)
        inspect_csv(path, samples_out=args.samples)

    if args.samples:
        print(f"\nAmostras gravadas em: {args.samples}")


if __name__ == "__main__":
    main()
