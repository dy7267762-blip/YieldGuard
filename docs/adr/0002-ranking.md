# 0002 · Explainable sensor ranking

**Accepted.** Use the absolute difference in observed pass and failure means divided by the pooled within-class sample standard deviation. The pooled variance is the sum of the two sample variances weighted by their degrees of freedom, divided by their combined degrees of freedom. Sort the score rounded to eight decimals descending, then sensor ID ascending. All inputs are deterministic and no sampling seed is needed.

Avoid imputing missing readings. Exclude constant signals, over 50% missing, fewer than two readings in either class or zero pooled variance. Flag outliers outside Q1 − 1.5 IQR to Q3 + 1.5 IQR, including off-quartile values when IQR is zero. Keep outliers in the score. Compared with a tree ensemble, this measure is transparent but sensitive to extremes and blind to interactions. It cannot establish causality.
