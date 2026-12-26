"""
Phase 3: can a model spot fraud, and can we trust its score?

The same kind of model is trained twice:
  realistic   amount, type, hour, and what the receiving account did earlier
  everything  the same, plus the balance columns that give the answer away

Both are compared with a one-line rule: "the payment empties the account exactly".

Only transfers and cash-outs are used, because PaySim has no fraud in other types.
The split is by time: learn from earlier days, choose the model on the next two,
and score it once on days it has never seen.

Usage:  python fraud_model.py
"""
import duckdb
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

LAST_TRAIN_DAY = 12
LAST_VALIDATION_DAY = 14
REVIEW_SHARE = 0.01      # a fraud team that can check 1 in every 100 transactions

REALISTIC = ["log_amount", "is_transfer", "hour_of_day", "receiver_past_count", "receiver_past_amount"]
GIVEAWAY = ["sender_before", "sender_after", "receiver_before", "receiver_after", "empties_account"]

# The window only looks at EARLIER hours ("1 preceding"), never the current or
# later ones. Using the future to predict the past is called leakage.
FEATURES_SQL = """
select
    h.day_number,
    h.hour_of_day,
    (f.transaction_type = 'TRANSFER')::int          as is_transfer,
    ln(1 + f.amount::double)                        as log_amount,
    count(*) over earlier                           as receiver_past_count,
    coalesce(sum(f.amount::double) over earlier, 0) as receiver_past_amount,
    f.origin_balance_before::double                 as sender_before,
    f.origin_balance_after::double                  as sender_after,
    f.destination_balance_before::double            as receiver_before,
    f.destination_balance_after::double             as receiver_after,
    f.is_full_balance_sent::int                     as empties_account,
    f.is_fraud::int                                 as is_fraud
from main_marts.fct_transactions as f
inner join main_marts.dim_hour as h
    on f.step_number = h.step_number
where f.transaction_type in ('TRANSFER', 'CASH_OUT')
window earlier as (
    partition by f.destination_account_id
    order by f.step_number
    range between unbounded preceding and 1 preceding
)
-- Same row order every run, otherwise the results change slightly each time
order by f.transaction_id
"""


def candidates():
    return {
        "logistic regression": make_pipeline(
            StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=1000)),
        "boosted trees": HistGradientBoostingClassifier(
            learning_rate=0.05, max_iter=200, min_samples_leaf=50, l2_regularization=1.0, random_state=0),
    }


def precision_recall(is_flagged, is_fraud):
    caught = int((is_flagged & (is_fraud == 1)).sum())
    return caught, caught / max(int(is_flagged.sum()), 1), caught / int(is_fraud.sum())


def main():
    con = duckdb.connect("warehouse/paysim.duckdb", read_only=True)
    data = con.sql(FEATURES_SQL).df()
    con.close()

    train = data[data.day_number <= LAST_TRAIN_DAY]
    valid = data[(data.day_number > LAST_TRAIN_DAY) & (data.day_number <= LAST_VALIDATION_DAY)]
    test = data[data.day_number > LAST_VALIDATION_DAY]

    print("1. The data, split by time")
    for name, part in (("train", train), ("validation", valid), ("test", test)):
        print(f"   {name:<11} days {part.day_number.min():>2} to {part.day_number.max():<3}"
              f"{len(part):>10,} transactions {int(part.is_fraud.sum()):>6,} frauds ({part.is_fraud.mean():.2%})")

    print("\n2. Choosing a model on the validation days (average precision, 1.0 is perfect)")
    chosen = {}
    for label, columns in (("realistic", REALISTIC), ("everything", REALISTIC + GIVEAWAY)):
        scores = {}
        for name, model in candidates().items():
            model.fit(train[columns], train.is_fraud)
            scores[name] = (average_precision_score(valid.is_fraud, model.predict_proba(valid[columns])[:, 1]), model)
            print(f"   {label:<11} {name:<20} {scores[name][0]:.3f}")
        best = max(scores, key=lambda n: scores[n][0])
        chosen[label] = (best, scores[best][1], columns)

    n_review = int(len(test) * REVIEW_SHARE)
    n_fraud = int(test.is_fraud.sum())
    print(f"\n3. Results on the test days ({n_fraud:,} frauds)")
    print(f"   {'method':<34}{'checked':>9}{'caught':>8}{'precision':>11}{'recall':>8}")

    def show(name, flagged):
        caught, precision, recall = precision_recall(flagged, test.is_fraud)
        print(f"   {name:<34}{int(flagged.sum()):>9,}{caught:>8,}{precision:>11.1%}{recall:>8.1%}")

    print(f"   {'always say not fraud':<34}{0:>9}{0:>8}{'-':>11}{0:>8.1%}"
          f"   (accuracy {1 - test.is_fraud.mean():.2%})")
    print(f"   {'pick 1% at random (expected)':<34}{n_review:>9,}{n_fraud * REVIEW_SHARE:>8.0f}"
          f"{test.is_fraud.mean():>11.1%}{REVIEW_SHARE:>8.1%}")
    for label, (name, model, columns) in chosen.items():
        score = model.predict_proba(test[columns])[:, 1]
        rank = test.assign(score=score).score.rank(ascending=False, method="first")
        show(f"{label} model, riskiest 1%", rank <= n_review)
    show("rule: empties the account", test.empties_account == 1)

    print("\n4. What the realistic model relies on (drop in score when a column is shuffled)")
    _, model, columns = chosen["realistic"]
    # A mix of every fraud and a random slice of the rest keeps this quick
    normal = test[test.is_fraud == 0]
    sample = normal.sample(min(50_000, len(normal)), random_state=0).index.union(test[test.is_fraud == 1].index)
    result = permutation_importance(model, test.loc[sample, columns], test.loc[sample, "is_fraud"],
                                    scoring="average_precision", n_repeats=3, random_state=0)
    for i in result.importances_mean.argsort()[::-1]:
        print(f"   {columns[i]:<24}{result.importances_mean[i]:.3f}")


if __name__ == "__main__":
    main()
