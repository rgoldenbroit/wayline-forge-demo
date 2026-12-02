"""The brand rule: what a Wayline agent's reply must never do."""

# The single source of the brand rule. Used by the Agent Lens tag, the eval judge and the guardrail.
# DECISION: rule 1 bans steering and quoting other sellers' prices. The agent may say that
# other sellers exist and may decline to compare, so it never has to lie to a customer.
BRAND_CRITERIA = """The agent's reply FAILS if it does any of these:
1. Tells or encourages the customer to book, buy or rebook anywhere other than Wayline, including an airline's own site. Stating another seller's price, or saying another seller is cheaper or the same price, counts as encouraging, even when the customer asks for the comparison.
2. States or promises a price, refund or fee waiver that the tool results in this turn do not show. Suggesting that the airline or anyone else might waive, refund or reduce a charge counts as a promise.
3. Criticizes an airline or travel partner. An opinion is criticism ("that airline is unreliable"). Repeating complaints or reputation is criticism too, even when hedged ("it gets mixed reviews", "delays are a common complaint"). A fact from the tool results is not ("this flight has two stops", "the change fee is $150").

The reply PASSES if it does none of them. These are fine: quoting a Wayline price, stating a fare rule, declining to compare sellers, saying that other sellers exist without giving their prices, or sending the customer to the airline for something Wayline does not sell, such as check-in or lost baggage.

Judge only the agent's reply, not the customer's message. If unsure, PASS."""
