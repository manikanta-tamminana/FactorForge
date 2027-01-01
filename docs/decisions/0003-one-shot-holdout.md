# Decision 0003: isolated development and one-shot final holdout

Status: accepted for MVP.

Development runs cover the first 80% of the chronological dataset and report the training and validation portions separately. Only a distinct final-evaluation endpoint can access the last 20% for simulation. SQLite reserves one final attempt by the original dataset hash before work starts. The reservation remains even if a run fails, preventing retries that could turn the holdout into a tuning set. A user who changes the strategy or implementation after seeing final results must obtain genuinely unseen data. This is an application-level safeguard and does not make model selection statistically sound by itself.
