# Native DeepSeek cost estimator

The original offline HTML and Streamlit scenarios are unchanged. Run `python native_calculator.py` with Python Tk installed. The local estimate uses the DeepSeek public USD peak/off-peak price snapshot dated 2026-11-28, with cached input, uncached input and output tokens separately. Period is user-selected, not inferred from timezone/holidays. Estimates exclude extra tools, tax and FX and are not historical usage or savings.

The optional masked key prompt invokes the official HTTPS GET /user/balance endpoint once, with no redirects, no key persistence and no inference. Balance is account balance, not spending history or a budget. Never embed customer API keys in public JavaScript. Use separate keys for business tenants; future shared AI gateway should own provider calls and budgets. Tests are mocked, and no live account query is part of tests.

Sources: https://api-docs.deepseek.com/quick_start/pricing/ and https://api-docs.deepseek.com/api/get-user-balance/ .
