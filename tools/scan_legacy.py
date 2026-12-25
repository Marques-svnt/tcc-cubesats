#!/usr/bin/env python3
"""Varre fontes e scripts em busca de valores e afirmações legadas/proibidas."""
import re, sys, pathlib

PATTERNS = {
    # afirmações proibidas
    "nu_eff -0.428/-0.43": r"[-−]\s*0[.,]4(28|3)\b",
    "-12.6 dB / attenuation": r"12[.,]6\s*dB|[-−]\s*10\s*dB|76[.,]5\s*%|75[.,]0\s*%",
    "Design/Projeto #28": r"#\s*28\b|#\s*0?7\b|#\s*0?9\b",
    "0.116 kg / 62.5%": r"0[.,]116\s*kg|62[.,]5\s*%|31[.,]5\s*%|283[.,]0\s*g|\b413\b",
    "579.6 Hz / 2.82 Grms": r"579[.,]6|2[.,]82\s*G",
    "D legado": r"0[.,]04(58|55|39|26)\b|\bD[_a-z]*\s*=\s*0[.,]0(72|82)\b",
    "342800 nós / GCI": r"342[.,\s]?800|1[.,\s]?028[.,\s]?400|GCI[_a-z]*\s*=|0[.,]23\s*%",
    "números herdados": r"534[.,]38|548[.,]2|70[.,]80|174[.,]1|\+\s*1[.,]34\b|\+\s*0[.,](246|057|033|018|102)\b|\+\s*4[.,]34\b",
    "SRS como verificado": r"MS[_\\{ ]*shock|50[.,]76|\+\s*0[.,]575|verifying that the auxetic",
    "2D nu errado": r"[-−]\s*1[23][.,](63|81)\b",
    "rho/E analíticos x0": r"0[.,]1252|0[.,]10497|334[.,]28|1[.,]066\s*GPa|3[.,]055\s*MPa",
    "PSD errada": r"0[.,]005[.,]?3|\+\s*3[.,]?0?\s*dB|9[.,]95\s*g",
    "folga 10.74": r"10[.,]74\s*mm",
    "Kt legado": r"K_?\{?t\}?\s*\\?approx\s*[12][.,](26|56)|≈\s*1[.,]26",
    "ferramentas não executadas": r"CalculiX|pre-?stress|SOLVEUR.*40|twelve frequencies",
    "speedup": r"five orders|100[.,\s]?000\s*[×x]|40[.,]0\s*[×x]|219\s*s\b|60\s*(and|a|to)\s*180",
    "normas erradas": r"5020B|V\s*&\s*V\s*20|V\\&V 20",
    "selos indevidos": r"(?i)\bcertif(ied|icad)|APPROVED|qualified process",
    "auxético/blindagem": r"(?i)auxetic (panel|core|metamaterial core)|painel auxético|n[úu]cleo metamaterial aux|FGL|functionally graded|shield|blindagem",
    "viés com sinal invertido": r"(?i)exploits the surrogate|explora o erro",
    "TCC legado": r"250 amostras|Hardware TRL",
    "ref legada": r"(?i)separation-shock",
    "theta negativo": r"\\theta\s*<\s*0|θ\s*<\s*0|-35[.,]0\s*\^?\\?circ?\s*\\le",
}
EXT = {".tex", ".bib", ".py", ".md", ".json", ".yaml", ".yml", ".csv", ".txt"}

def main(roots):
    hits = 0
    for root in roots:
        root_path = pathlib.Path(root)
        candidates = [root_path] if root_path.is_file() else list(root_path.rglob("*"))
        for p in candidates:
            if p.suffix.lower() not in EXT or not p.is_file():
                continue
            try:
                lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
            except Exception:
                continue
            for i, line in enumerate(lines, 1):
                for name, pat in PATTERNS.items():
                    if re.search(pat, line):
                        hits += 1
                        print(f"[{name}] {p}:{i}: {line.strip()[:160]}")
    print(f"\nTotal de ocorrências: {hits}")
    sys.exit(1 if hits else 0)

if __name__ == "__main__":
    main(sys.argv[1:] or ["."])
