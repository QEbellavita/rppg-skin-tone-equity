#!/usr/bin/env python3
"""
MMPD skin-tone-axis scorer. Streams the preprocessed slice from its zip rather
than extracting ~11GB to disk.

Cross-dataset protocol: PhysNet pretrained on another corpus -> tested on the
MMPD preprocessed PhysNet slice (all LED-low + Stationary, so only skin tone
varies). Computes per-Fitzpatrick HR-MAE against MMPD ground truth.

This public scorer covers a stationary skin-tone comparison only. It does not
contain an unpublished motion-study plan.

Usage:
    python mmpd_skintone_score.py <weights.pth> [max_subjects] [max_chunks_per_subj]

Run from inside an rPPG-Toolbox checkout ;  it imports neural_methods and
evaluation from there. Set MMPD_SLICE_ZIP to point at your copy of the slice.
"""
import sys, os, io, zipfile, re
import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from neural_methods.model.PhysNet import PhysNet_padding_Encoder_Decoder_MAX
from evaluation.post_process import calculate_metric_per_video

ZIP = os.environ.get("MMPD_SLICE_ZIP", "")
if not ZIP:
    sys.exit("Set MMPD_SLICE_ZIP to the preprocessed MMPD PhysNet slice zip.")
FS = 30

def load_model(wpath):
    m = PhysNet_padding_Encoder_Decoder_MAX(frames=128)
    sd = torch.load(wpath, map_location='cpu', weights_only=True)
    sd = { k.replace('module.', ''): v for k, v in sd.items() }
    m.load_state_dict(sd)
    m.eval()
    return m

def main():
    wpath = sys.argv[1]
    max_subj = int(sys.argv[2]) if len(sys.argv) > 2 else 999
    max_chunks = int(sys.argv[3]) if len(sys.argv) > 3 else 999
    z = zipfile.ZipFile(ZIP)
    inputs = sorted(n for n in z.namelist()
                    if re.search(r'_input\d+\.npy$', n) and '/._' not in n)
    # group by subject-condition prefix
    bysubj = {}
    for n in inputs:
        base = os.path.basename(n)
        pref = base.split('_input')[0]
        bysubj.setdefault(pref, []).append(n)
    model = load_model(wpath)
    print(f"weights={os.path.basename(wpath)}  subjects={len(bysubj)} (cap {max_subj}), chunks/subj cap {max_chunks}")
    per_skin = {}   # skin -> list of abs HR error
    import time
    for si, (pref, chunks) in enumerate(sorted(bysubj.items())):
        if si >= max_subj: break
        skin = re.search(r'_S(\d+)_', pref).group(1)
        chunks = sorted(chunks, key=lambda x: int(re.search(r'_input(\d+)\.npy$', x).group(1)))[:max_chunks]
        preds, labs = [], []
        for n in chunks:
            x = np.load(io.BytesIO(z.read(n)))            # (T,H,W,C)
            t = torch.from_numpy(x).permute(3, 0, 1, 2).unsqueeze(0).float()  # (1,C,T,H,W)
            with torch.no_grad():
                rppg, *_ = model(t)
            preds.append(rppg.squeeze().cpu().numpy())
            labs.append(np.load(io.BytesIO(z.read(n.replace('_input', '_label')))))
        pred = np.concatenate(preds); lab = np.concatenate(labs)
        hr_lab, hr_pred, snr, macc = calculate_metric_per_video(   # NOTE: returns (label, pred, ...)
            pred, lab, fs=FS, diff_flag=True, use_bandpass=True, hr_method='FFT')
        err = abs(hr_pred - hr_lab)
        per_skin.setdefault(skin, []).append((err, macc))
        print(f"  [{si+1}] {pref[:34]:34s} Fitz{skin} HRgt={hr_lab:5.1f} HRpred={hr_pred:5.1f} |err|={err:5.1f} MACC={macc:.2f}")
    print("\n=== per-Fitzpatrick HR-MAE (skin-tone axis, stationary) ===")
    light = []; dark = []
    for s in sorted(per_skin):
        errs = [e for e, _ in per_skin[s]]; maccs = [m for _, m in per_skin[s]]
        print(f"  Fitz{s}: MAE={np.mean(errs):5.2f}  median={np.median(errs):5.2f}  MACC={np.mean(maccs):.2f}  (n={len(errs)})")
        (dark if s in ('5','6') else light).extend(per_skin[s])
    if light and dark:
        le = [e for e, _ in light]; de = [e for e, _ in dark]
        lm = [m for _, m in light]; dm = [m for _, m in dark]
        print(f"\n  LIGHT (Fitz3-4): MAE={np.mean(le):5.2f} median={np.median(le):5.2f} MACC={np.mean(lm):.2f} (n={len(le)})")
        print(f"  DARK  (Fitz5-6): MAE={np.mean(de):5.2f} median={np.median(de):5.2f} MACC={np.mean(dm):.2f} (n={len(de)})")
        print(f"  -> MAE equity gap = {np.mean(de)-np.mean(le):+5.2f} bpm | median gap = {np.median(de)-np.median(le):+5.2f} bpm")

if __name__ == '__main__':
    main()
