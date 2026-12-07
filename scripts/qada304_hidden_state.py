#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""QADA-304: supervised binary latent-state filtering; no recovery authority."""
from __future__ import annotations

import argparse
from collections import Counter
from decimal import Decimal, localcontext, ROUND_HALF_EVEN
from fractions import Fraction as F
import itertools
import json
import os
from pathlib import Path
import sys
import tempfile

import qada303_archive as archive

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "50c61cd5cdd32a96f87426669e5ae73b4c4b4da3"
SOURCES = ("scripts/qada304_hidden_state.py", "tests/test_qada304.py",
           "research/QADA304_PROTOCOL.md") + archive.SOURCES
canonical, sha = archive.canonical, archive.sha
git, git_id = archive.git, archive.git_id
execution_provenance = archive.diagnostic.execution_provenance
validate_provenance = archive.diagnostic.validate_provenance
open_temp = archive.publication.open_temp
LABELS = archive.FAMILIES
METHODS = ("frequency", "exact", "markov", "hmm")
UNKNOWN = "UNKNOWN"
HORIZON = 12
THRESHOLD = F(3,5)
MAX_RECEIPT = 4_000_000

_loaded_bytes = Path(__file__).read_bytes()
_loaded_code = sys._getframe().f_code
if compile(_loaded_bytes, _loaded_code.co_filename, "exec",
           dont_inherit=True, optimize=sys.flags.optimize) != _loaded_code:
    raise RuntimeError("QADA-304 executing code differs from source snapshot")
LOADED_SHA = sha(_loaded_bytes)
del _loaded_bytes, _loaded_code


def demand(ok, message):
    if not ok:
        raise ValueError(message)


def bits(tape):
    archive.validate_tape(tape)
    return tuple(map(int,tape))


def draw(*parts):
    return bytes.fromhex(sha(("qada304-v1:" + ":".join(map(str,parts))).encode("ascii")))


def corrupt(clean, threshold, *identity):
    raw = draw("noise",*identity)
    return "".join(str(int(c) ^ int(raw[i]<threshold)) for i,c in enumerate(clean))


def training(records):
    # Only the complete audited QADA-303 historical corpus is admitted.
    expected = archive.history_records()
    demand(sorted(map(canonical,records)) == sorted(map(canonical,expected)),
           "training requires the complete replayed historical corpus")
    return [{"id":r["id"],"label":r["label"],"latent":r["tape"],
             "observed":corrupt(r["tape"],32,"train",r["id"])}
            for r in sorted(records,key=lambda r:r["id"])]


def audited_training():
    # Fresh ephemeral archive, not a migration of any owner's old database.
    bind = archive.binding()
    with tempfile.TemporaryDirectory(prefix="qada304-") as directory:
        path = Path(directory)/"history.sqlite3"
        archive.provision(path,bind)
        archive.append(path,bind,archive.history_records())
        with archive.read_snapshot(path,bind) as (_,rows,root):
            records = [json.loads(row[3]) for row in rows]
            return training(records),root


def cohort():
    rows = []
    # Complete groups are distinct from training; known families remain
    # represented in both splits, so this is not an unseen-family claim.
    for family in LABELS:
        for group, threshold in (("clean",0),("noisy",64)):
            for i in range(16):
                raw = draw("eval",family,group,i)
                if family in ("period2","period3"):
                    p = int(family[-1])
                    clean = "".join(str(int(j%p == raw[0]%p)) for j in range(12))
                elif family == "burst":
                    start = raw[0]%10
                    clean = "".join(str(int(start<=j<start+3)) for j in range(12))
                else:
                    clean = "".join(str(v%2) for v in raw[:12])
                rows.append({"id":f"eval:{family}:{group}:{i:02d}",
                             "family":family,"group":family+":"+group,
                             "truth":family,
                             "tape":corrupt(clean,threshold,"eval",family,group,i)})
    # Entire generator families absent from training; never tune on them.
    for family in ("period5","block_switch"):
        for i in range(32):
            raw = draw("unseen",family,i)
            if family == "period5":
                clean = "".join(str(int(j%5 == raw[0]%5)) for j in range(12))
            else:
                clean = "".join(str((raw[0]%2) ^ ((j//6)%2)) for j in range(12))
            rows.append({"id":f"unseen:{family}:{i:02d}","family":family,
                         "group":family,"truth":UNKNOWN,
                         "tape":corrupt(clean,32,"unseen",family,i)})
    return rows


def distribution(counts):
    # Add-one smoothing: every permitted event has positive probability.
    total = sum(counts)+len(counts)
    return tuple(F(n+1,total) for n in counts)


def transitions(sequences):
    counts = [[0,0],[0,0]]
    for seq in sequences:
        for a,b in zip(seq,seq[1:]):
            counts[a][b] += 1
    return tuple(distribution(row) for row in counts)


def fit(rows, labels=LABELS):
    demand(type(labels) is tuple and len(labels) in (3,4)
           and labels == tuple(label for label in LABELS if label in labels),
           "invalid training vocabulary")
    demand(type(rows) is list and len(rows)==64*len(labels), "training size mismatch")
    demand(all(row["label"] in labels for row in rows), "excluded training label")
    models = {}
    exact = {}
    for label in labels:
        subset = [row for row in rows if row["label"]==label]
        demand(len(subset)==64,"training label count mismatch")
        obs = [bits(row["observed"]) for row in subset]
        latent = [bits(row["latent"]) for row in subset]
        emissions = [[0,0],[0,0]]
        for x,y in zip(latent,obs):
            for h,o in zip(x,y):
                emissions[h][o] += 1
        models[label] = {
            "frequency":distribution([sum(seq.count(v) for seq in obs) for v in (0,1)]),
            "markov_initial":distribution([sum(seq[0]==v for seq in obs) for v in (0,1)]),
            "markov_transition":transitions(obs),
            "hmm_initial":distribution([sum(seq[0]==v for seq in latent) for v in (0,1)]),
            "hmm_transition":transitions(latent),
            "hmm_emission":tuple(distribution(row) for row in emissions),
        }
        for row in subset:
            exact.setdefault(row["observed"],Counter())[label] += 1
    return models,exact


def forward(initial, transition, emission, observations):
    # Bounded exact rational forward algorithm; no underflow.
    demand(1<=len(observations)<=HORIZON
           and all(type(x) is int and x in (0,1) for x in observations),
           "invalid observation sequence")
    alpha = tuple(initial[h]*emission[h][observations[0]] for h in (0,1))
    for o in observations[1:]:
        alpha = tuple(emission[h][o]*sum(alpha[k]*transition[k][h] for k in (0,1))
                      for h in (0,1))
    return sum(alpha)


def scores(models, exact, tape, method):
    obs = bits(tape)
    demand(method in METHODS,"invalid inference method")
    labels = tuple(label for label in LABELS if label in models)
    demand(len(labels) in (3,4) and set(labels)==set(models), "invalid model vocabulary")
    if method == "exact":
        counts = exact.get(tape,{})
        demand(set(counts).issubset(labels), "excluded exact-history label")
        # Smoothing produces a score distribution even for missing matches.
        return tuple(F(counts.get(label,0)+1) for label in labels)
    values = []
    for label in labels:
        model = models[label]
        if method == "frequency":
            value = F(1)
            for o in obs:
                value *= model["frequency"][o]
        elif method == "markov":
            value = model["markov_initial"][obs[0]]
            for a,b in zip(obs,obs[1:]):
                value *= model["markov_transition"][a][b]
        else:
            value = forward(model["hmm_initial"],model["hmm_transition"],
                            model["hmm_emission"],obs)
        values.append(value)
    return tuple(values)


def predict(models, exact, tape, method):
    likelihoods = scores(models,exact,tape,method)
    total = sum(likelihoods)
    demand(total>0,"invalid likelihood sum")
    probabilities = tuple(v/total for v in likelihoods)
    top = max(probabilities)
    labels = tuple(label for label in LABELS if label in models)
    winners = [label for label,p in zip(labels,probabilities) if p==top]
    reason = "CLASSIFIED"
    if method == "exact" and not exact.get(tape):
        reason = "NO_HISTORY"
    elif method == "exact" and len(exact[tape])>1:
        reason = "AMBIGUOUS_HISTORY"
    elif len(winners)!=1:
        reason = "TIE"
    elif top<THRESHOLD:
        reason = "LOW_CONFIDENCE"
    return {"decision":winners[0] if reason=="CLASSIFIED" else UNKNOWN,
            "reason":reason,"posterior":probabilities,"authority":"NONE"}


def serialize(value):
    if isinstance(value,F):
        return [value.numerator,value.denominator]
    if isinstance(value,dict):
        return {k:serialize(v) for k,v in value.items()}
    if isinstance(value,(tuple,list)):
        return [serialize(v) for v in value]
    return value


def micro(value):
    return round(value*1_000_000)


def log_loss_micro(p):
    with localcontext() as ctx:
        ctx.prec = 48
        ctx.rounding = ROUND_HALF_EVEN
        value = -(Decimal(p.numerator)/Decimal(p.denominator)).ln()
        return int((value*1_000_000).to_integral_value())


def metrics(rows, active_labels=LABELS):
    labels = active_labels+(UNKNOWN,)
    confusion = {truth:{decision:0 for decision in labels} for truth in labels}
    bins = [{"count":0,"correct":0,"confidence_sum_micro":0} for _ in range(10)]
    known = loss = brier = classified = correct = unseen = unseen_rejected = 0
    reasons = Counter()
    for truth,result in rows:
        decision = result["decision"]
        probabilities = result["posterior"]
        confusion[truth][decision] += 1
        reasons[result["reason"]] += 1
        classified += decision!=UNKNOWN
        correct += decision!=UNKNOWN and decision==truth
        if truth==UNKNOWN:
            unseen += 1
            unseen_rejected += decision==UNKNOWN
            continue
        known += 1
        target = active_labels.index(truth)
        loss += log_loss_micro(probabilities[target])
        brier += micro(sum((p-int(i==target))**2 for i,p in enumerate(probabilities)))
        top = max(probabilities)
        # Top-label calibration, including abstained known-class examples.
        i = min(9,int(top*10))
        bins[i]["count"] += 1
        bins[i]["confidence_sum_micro"] += micro(top)
        bins[i]["correct"] += probabilities.count(top)==1 and probabilities[target]==top
    return {"total":len(rows),"known":known,"unseen":unseen,
            "classified":classified,"correct_classified":correct,
            "unseen_rejected":unseen_rejected,"confusion":confusion,
            "reasons":dict(sorted(reasons.items())),"known_logloss_sum_micro":loss if known else None,
            "known_brier_sum_micro":brier if known else None,
            "known_calibration_bins":bins}


def family_blocked(train, trials):
    # The entire held-out generator is excluded from the fit and lookup.
    # It is UNKNOWN for this fold, not a class the model can learn to name.
    folds = {}
    for heldout in LABELS:
        labels = tuple(label for label in LABELS if label != heldout)
        subset = [row for row in train if row["label"] in labels]
        evaluation = [dict(trial, truth=UNKNOWN) for trial in trials
                      if trial["family"] == heldout]
        demand(len(subset)==192 and len(evaluation)==32
               and {row["label"] for row in subset}.isdisjoint(
                   {trial["family"] for trial in evaluation}),
               "family holdout overlap or size mismatch")
        models, exact = fit(subset, labels)
        outcomes = []
        reports = {}
        for method in METHODS:
            pairs = []
            for trial in evaluation:
                prediction = predict(models, exact, trial["tape"], method)
                outcomes.append({"method":method,"id":trial["id"],
                                 "prediction":serialize(prediction)})
                pairs.append((UNKNOWN,prediction))
            reports[method] = metrics(pairs, labels)
        folds[heldout] = {
            "heldout_family":heldout,"active_labels":list(labels),
            "training_ids":[row["id"] for row in subset],
            "training_sha256":sha(canonical(subset)),
            "training_count":len(subset),
            "evaluation":evaluation,"evaluation_sha256":sha(canonical(evaluation)),
            "models":serialize(models),"exact":serialize(exact),
            "outcomes":outcomes,"metrics":reports,
        }
    totals = {}
    for method in METHODS:
        rejected = sum(fold["metrics"][method]["unseen_rejected"]
                       for fold in folds.values())
        count = sum(fold["metrics"][method]["total"] for fold in folds.values())
        totals[method] = {"total":count,"unseen_rejected":rejected,
                          "false_known_classifications":count-rejected}
    return {"folds":folds,"totals":totals,
            "interpretation":"leave-one-generator-out rejection; not closed-set accuracy"}


def analyze(train,root):
    models,exact = fit(train)
    trials = cohort()
    outcomes = []
    all_metrics = {}
    for method in METHODS:
        pairs = []
        for trial in trials:
            result = predict(models,exact,trial["tape"],method)
            pairs.append((trial["truth"],result))
            outcomes.append({"method":method,"id":trial["id"],"prediction":serialize(result)})
        groups = sorted({trial["group"] for trial in trials})
        all_metrics[method] = {"aggregate":metrics(pairs),"groups":{
            group:metrics([pair for trial,pair in zip(trials,pairs) if trial["group"]==group])
            for group in groups}}
    return {"archive_root":root,"training_sha256":sha(canonical(train)),
            "training_count":len(train),"evaluation_sha256":sha(canonical(trials)),
            "evaluation":trials,"models":serialize(models),"exact":serialize(exact),
            "outcomes":outcomes,"metrics":all_metrics,
            "family_blocked":family_blocked(train,trials),
            "threshold":[3,5],"authority":"NONE"}


def source_snapshot():
    commit = git_id("HEAD")
    tree = git_id(commit+"^{tree}")
    hashes = {}
    for path in SOURCES:
        raw = (ROOT/path).read_bytes()
        demand(raw==git("cat-file","blob",commit+":"+path),"source differs: "+path)
        hashes[path] = sha(raw)
    demand(hashes[SOURCES[0]]==LOADED_SHA,"loaded source mismatch")
    archived = archive.source_snapshot()
    demand(archived["commit"]==commit and archived["tree"]==tree
           and all(hashes[p]==h for p,h in archived["source_sha256"].items()),
           "archive dependency snapshot mismatch")
    demand(git_id("HEAD")==commit,"Git HEAD changed")
    return {"commit":commit,"tree":tree,"source_sha256":hashes}


def require_snapshot(snapshot):
    demand(source_snapshot()==snapshot,"source snapshot changed")


def experiment(snapshot=None):
    if snapshot is None:
        snapshot = source_snapshot()
    require_snapshot(snapshot)
    train,root = audited_training()
    result = analyze(train,root)
    require_snapshot(snapshot)
    return {"schema":"qada304-v2","algorithm":"supervised-binary-hmm-v1",
            "baseline":BASELINE,"source_sha256":snapshot["source_sha256"],
            "result":result,"result_sha256":sha(canonical(result))}


def receipt(snapshot=None):
    if snapshot is None:
        snapshot = source_snapshot()
    result = experiment(snapshot)
    result["provenance"] = execution_provenance(snapshot)
    require_snapshot(snapshot)
    return canonical(result)


def create(path):
    snapshot = source_snapshot()
    data = receipt(snapshot)
    if len(data) > MAX_RECEIPT:
        raise ValueError("receipt exceeds bound")
    if path.name in ("", ".", ".."):
        raise ValueError("expected a receipt filename")
    # All operations refer to the originally opened directory inode, even
    # if its pathname is subsequently renamed or replaced.
    with archive.source_write_lock():
        require_snapshot(snapshot)
        return publish(path, data, snapshot)


def publish(path, data, snapshot):
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fd, name = open_temp(directory)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            require_snapshot(snapshot)
            os.link(name, path.name, src_dir_fd=directory,
                    dst_dir_fd=directory, follow_symlinks=False)
            try:
                os.fsync(directory)
            except OSError as exc:
                raise OSError("receipt published in opened directory; "
                              "directory durability unconfirmed: "
                              + path.name) from exc
        finally:
            try:
                os.unlink(name, dir_fd=directory)
            except OSError as exc:
                print(f"QADA-304: warning: temporary cleanup failed: {name}: {exc}",
                      file=sys.stderr)
    finally:
        os.close(directory)
    try:
        require_snapshot(snapshot)
    except (ValueError,OSError) as exc:
        raise ValueError("receipt published under recorded source; live source changed") from exc
    return sha(data)


def verify(path):
    with path.open("rb") as stream:
        data = stream.read(MAX_RECEIPT+1)
    if len(data) > MAX_RECEIPT:
        raise ValueError("receipt exceeds bound")
    try:
        recorded = json.loads(data)
    except (ValueError, RecursionError) as exc:
        raise ValueError("invalid receipt JSON") from exc
    if type(recorded) is not dict:
        raise ValueError("invalid receipt object")
    snapshot = source_snapshot()
    provenance = recorded.get("provenance")
    validate_provenance(provenance, snapshot)
    expected = experiment(snapshot)
    # Historical environment is descriptive metadata, not replay-authenticated.
    # The exact checked-out commit/tree and source bytes are still mandatory.
    expected["provenance"] = provenance
    require_snapshot(snapshot)
    if canonical(expected) != data:
        raise ValueError("receipt differs from complete semantic replay")
    return sha(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command",required=True)
    for command in ("create","verify"):
        sub.add_parser(command).add_argument("path",type=Path)
    sub.add_parser("summary")
    args = parser.parse_args()
    try:
        if args.command=="summary":
            result = experiment()["result"]
            print(canonical({"original_cohort":result["metrics"],
                             "family_blocked":result["family_blocked"]["totals"]}).decode("ascii"),end="")
        elif args.command=="create":
            print(create(args.path))
        else:
            print(verify(args.path))
    except (ValueError,OSError) as exc:
        parser.exit(1,f"QADA-304: {exc}\n")


if __name__=="__main__":
    main()
