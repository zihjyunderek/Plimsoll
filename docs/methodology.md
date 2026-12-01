# Methodology

Every estimator and test in Plimsoll is listed here with its formula, its source and the test that pins it. Conventions: returns $r_t$ (a gain is positive); VaR and ES are positive losses at confidence level $c$ (0.99 means the 1% tail), $\alpha = 1 - c$; a forecast for day $t$ uses returns before $t$ only.

## 1. Estimators (`plimsoll.var`)

| Method | Forecast for day $t$ | Source | Pinned by |
| --- | --- | --- | --- |
| `historical` | $\mathrm{VaR} = -\hat q_\alpha$, the empirical $\alpha$-quantile of the window; $\mathrm{ES}$ = mean loss beyond it | Jorion (2007), ch. 10 | `test_historical_on_known_sample` |
| `normal` | $\mathrm{VaR} = z_c \hat\sigma$, $\mathrm{ES} = \hat\sigma\,\phi(z_c)/\alpha$ | J.P. Morgan/Reuters (1996) | `test_normal_matches_closed_form` |
| `student_t` | unit-variance $t_\nu$ scaled by $\hat\sigma$; $\nu = 6/\hat\kappa + 4$ from the excess kurtosis $\hat\kappa$; $\mathrm{ES} = s\,\frac{f_\nu(q)}{\alpha}\frac{\nu + q^2}{\nu - 1}$ | Christoffersen (2012), ch. 6; McNeil, Frey & Embrechts (2005) | `test_student_t_*` |
| `ewma` | normal VaR on $\sigma^2_t = \lambda\sigma^2_{t-1} + (1-\lambda) r^2_{t-1}$, $\lambda = 0.94$ | J.P. Morgan/Reuters (1996) | `test_ewma_recursion_and_no_lookahead` |
| `fhs` | empirical quantile of $r_s/\sigma_s$ rescaled by $\sigma_t$ (EWMA filter) | Barone-Adesi, Giannopoulos & Vosper (1999); Hull & White (1998) | `test_rolling_uses_only_the_past` |

## 2. Backtests (`plimsoll.backtest`)

| Test | Statistic | Null distribution | Source |
| --- | --- | --- | --- |
| Unconditional coverage | $LR_{uc} = -2[\ell(\alpha) - \ell(\hat\pi)]$ on the breach count | $\chi^2_1$ | Kupiec (1995) |
| Independence | first-order Markov chain of breaches vs i.i.d. | $\chi^2_1$ | Christoffersen (1998) |
| Conditional coverage | $LR_{cc} = LR_{uc} + LR_{ind}$ | $\chi^2_2$ | Christoffersen (1998) |
| Dynamic quantile | $DQ = \mathrm{Hit}'X(X'X)^{-1}X'\mathrm{Hit}/(\alpha(1-\alpha))$, $X$ = constant, 4 lagged hits, VaR | $\chi^2_{6}$ | Engle & Manganelli (2004) |
| Traffic light | breaches in the last 250 days at 99%: 0-4 green, 5-9 yellow (plus factor 0.40-0.85), 10+ red | table | Basel Committee (1996) |
| Joint (VaR, ES) score | FZ0 loss, lower is better | model comparison | Patton, Ziegel & Chen (2019); Fissler & Ziegel (2016) |

Kupiec is defined at zero breaches ($0 \log 0 = 0$). These follow the papers; the G7-VaR thesis code kept three thesis-specific choices (NaN at zero breaches, Basel zones at every level, DQ without the intercept) that are not repeated here.

## 3. Book risk (`plimsoll.portfolio`, `plimsoll.limits`)

| Item | Definition | Source |
| --- | --- | --- |
| Component VaR | $\mathrm{CVaR}_i = w_i\,(\Sigma w)_i\,z_c/\sigma_p$, summing to the book's normal VaR | Jorion (2007), ch. 7 (Euler allocation) |
| Stress windows | cumulative return and maximum drawdown of the book inside named date windows | Basel Committee (2009), principles for stress testing |
| Limit status | utilisation = value / limit: within < 80%, warning 80-100%, breach > 100%, not set when the limit is null | house rule |

## 4. Roadmap (phase 2)

GARCH and GJR-GARCH (Bollerslev, 1986; Glosten, Jagannathan & Runkle, 1993), HAR (Corsi, 2009), EVT peaks over threshold (McNeil & Frey, 2000), the Acerbi-Székely (2014) ES tests, the Model Confidence Set (Hansen, Lunde & Nason, 2011), liquidity-adjusted VaR (Bangia et al., 1999), and the FRTB expected shortfall at 97.5% (Basel Committee, 2019).

## References

- Barone-Adesi, G., Giannopoulos, K. & Vosper, L. (1999). VaR without correlations for portfolios of derivative securities. *Journal of Futures Markets*, 19(5), 583-602.
- Basel Committee on Banking Supervision (1996). *Supervisory framework for the use of "backtesting" in conjunction with the internal models approach to market risk capital requirements.*
- Christoffersen, P. (1998). Evaluating interval forecasts. *International Economic Review*, 39(4), 841-862.
- Christoffersen, P. (2012). *Elements of Financial Risk Management* (2nd ed.). Academic Press.
- Engle, R. F. & Manganelli, S. (2004). CAViaR: Conditional autoregressive value at risk by regression quantiles. *Journal of Business & Economic Statistics*, 22(4), 367-381.
- Fissler, T. & Ziegel, J. F. (2016). Higher order elicitability and Osband's principle. *Annals of Statistics*, 44(4), 1680-1707.
- Hull, J. & White, A. (1998). Incorporating volatility updating into the historical simulation method for value-at-risk. *Journal of Risk*, 1(1), 5-19.
- J.P. Morgan/Reuters (1996). *RiskMetrics — Technical Document* (4th ed.).
- Jorion, P. (2007). *Value at Risk: The New Benchmark for Managing Financial Risk* (3rd ed.). McGraw-Hill.
- Kupiec, P. (1995). Techniques for verifying the accuracy of risk measurement models. *Journal of Derivatives*, 3(2), 73-84.
- McNeil, A. J., Frey, R. & Embrechts, P. (2005). *Quantitative Risk Management.* Princeton University Press.
- Patton, A. J., Ziegel, J. F. & Chen, R. (2019). Dynamic semiparametric models for expected shortfall (and value-at-risk). *Journal of Econometrics*, 211(2), 388-413.
