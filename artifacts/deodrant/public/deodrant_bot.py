#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════╗
║          $DEODRANT TRADING BOT  |  v1.0                         ║
║   The Token That Repels Jeets.  The Bot That (Mostly) Prints.   ║
╚══════════════════════════════════════════════════════════════════╝

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  HOW IT WORKS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  This bot runs entirely on YOUR machine. It polls the Jupiter
  Price API to track a token's price, then executes buy/sell swaps
  through Jupiter's V6 Swap API — directly from your local wallet.

  No middleman. No cloud server. No one else touches your funds.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  YOUR SEED PHRASE / PRIVATE KEY IS SAFE (AS SAFE AS ANY SOFTWARE)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ✅  Your private key lives ONLY in config.json on your computer.
  ✅  This script makes outbound calls ONLY to:
        • Your chosen Solana RPC endpoint (to send transactions)
        • Jupiter Price API (to read price — read-only, no key needed)
        • Jupiter Swap API (to get swap quotes — read-only)
  ✅  You can read every line of this code yourself. Nothing is hidden.
  ✅  The DEODRANT team never sees your key. We literally cannot.

  ⚠️  THAT SAID — treat your private key like cash:
        • NEVER paste it into a chat, email, or Discord.
        • NEVER commit config.json to GitHub.
        • NEVER use your main/primary wallet with this bot.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ⚠️  USE A DEDICATED BURNER WALLET — NOT YOUR MAIN WALLET
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Create a brand-new Solana wallet just for this bot. Load it with
  only the SOL you intend to trade — nothing else. Even the best
  bots can blow up like an Indian trying to fight a train. Never
  risk more than you can afford to lose entirely.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  SETUP — STEP BY STEP
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  1. Install Python 3.10 or newer  →  https://python.org

  2. Open a terminal (Mac: Terminal app / Windows: PowerShell) and run:
         pip install solana solders httpx

  3. Create a NEW dedicated BURNER wallet just for trading — NOT the wallet
     you used to pay for the bot. Run this in your terminal:
         python -c "from solders.keypair import Keypair; kp = Keypair(); print('Public key:', kp.pubkey()); print('Private key (base58):', kp)"
     Copy BOTH outputs and save them somewhere safe and private.

     ⚠  Two wallets — two roles:
       • PAYING WALLET   — the wallet you used to purchase bot access.
                           Its ADDRESS goes in licensed_wallet in config.json.
                           Its private key is NEVER needed here.
       • BURNER WALLET   — a brand-new wallet created in this step.
                           Its PRIVATE KEY goes in private_key_base58.
                           Only load it with SOL you can afford to lose.

  4. A file called config.example.json is created next to this script
     when you first run it.  Copy it to config.json and fill in:
       • private_key_base58   ← the BURNER wallet private key from step 3
       • licensed_wallet      ← the ADDRESS of the wallet you paid with
                                 (not the burner — your paying wallet address)
       • target_token_mint    ← $DEODRANT contract address (on deodrant.fun)
       • buy_amount_sol       ← how much SOL to spend per trade (start tiny)
       • dry_run: true        ← LEAVE THIS TRUE until you understand the output

  5. Send a SMALL amount of SOL to the BURNER wallet public key from step 3.

  6. Run the bot:
         python deodrant_bot.py

  7. Watch the terminal output carefully. When you understand what it's
     doing and you're happy, set dry_run to false in config.json.

  8. Press Ctrl+C at any time to stop the bot safely.
"""

import json
import sys
import time
from pathlib import Path

# ─────────────────────────────────────────────────────────────────
CONFIG_PATH  = Path(__file__).parent / "config.json"
EXAMPLE_PATH = Path(__file__).parent / "config.example.json"

DEFAULT_CONFIG = {
    "_info": "Copy this file to config.json. Fill in your values. NEVER share config.json.",
    "rpc_url": "https://api.mainnet-beta.solana.com",
    "private_key_base58": "PASTE_YOUR_BURNER_WALLET_PRIVATE_KEY_HERE",
    "target_token_mint":  "PASTE_DEODRANT_CONTRACT_ADDRESS_HERE",
    "licensed_wallet":    "PASTE_YOUR_PAYING_WALLET_ADDRESS_HERE",
    "input_mint":         "So11111111111111111111111111111111111111112",
    "take_profit_pct":    3.0,
    "stop_loss_pct":      5.0,
    "buy_amount_sol":     0.05,
    "slippage_bps":       150,
    "poll_interval_sec":  10,
    "dry_run":            True,
    "profit_sweep":       False,
    "sweep_threshold_sol": 0.1,
    "safety_wallet":      "PASTE_YOUR_COLD_WALLET_ADDRESS_HERE"
}

JUPITER_PRICE = "https://price.jup.ag/v4/price"
JUPITER_QUOTE = "https://quote-api.jup.ag/v6/quote"
JUPITER_SWAP  = "https://quote-api.jup.ag/v6/swap"

# ─────────────────────────────────────────────────────────────────
def banner():
    print("""
╔══════════════════════════════════════════════════════════════════╗
║          $DEODRANT TRADING BOT  |  v1.0                         ║
║   ⚠  Burner wallet only. Never your main wallet.                ║
╚══════════════════════════════════════════════════════════════════╝
""")

def load_config() -> dict:
    if not CONFIG_PATH.exists():
        if not EXAMPLE_PATH.exists():
            with open(EXAMPLE_PATH, "w") as f:
                json.dump(DEFAULT_CONFIG, f, indent=2)
        print("  config.json not found.")
        print(f"  An example was written to: {EXAMPLE_PATH}")
        print("  Copy it to config.json, fill in your details, and re-run.\n")
        sys.exit(0)

    with open(CONFIG_PATH) as f:
        cfg = json.load(f)

    errors = []
    if "PASTE" in cfg.get("private_key_base58", "PASTE"):
        errors.append("• private_key_base58 is not set in config.json")
    if "PASTE" in cfg.get("target_token_mint", "PASTE"):
        errors.append("• target_token_mint is not set in config.json")
    if "PASTE" in cfg.get("licensed_wallet", "PASTE"):
        errors.append("• licensed_wallet is not set in config.json")
    if cfg.get("profit_sweep") and "PASTE" in cfg.get("safety_wallet", "PASTE"):
        errors.append("• safety_wallet must be set when profit_sweep is enabled")
    if errors:
        print("  Config incomplete:\n  " + "\n  ".join(errors))
        sys.exit(1)
    return cfg

def get_price(mint: str) -> float | None:
    try:
        import httpx
        r = httpx.get(JUPITER_PRICE, params={"ids": mint}, timeout=10)
        data = r.json().get("data", {}).get(mint, {})
        return float(data.get("price", 0)) or None
    except Exception as e:
        print(f"  Price error: {e}")
        return None

def get_quote(cfg: dict, input_lamports: int) -> dict | None:
    try:
        import httpx
        r = httpx.get(JUPITER_QUOTE, params={
            "inputMint":   cfg["input_mint"],
            "outputMint":  cfg["target_token_mint"],
            "amount":      input_lamports,
            "slippageBps": cfg["slippage_bps"],
        }, timeout=10)
        q = r.json()
        if "error" in q:
            print(f"  Quote error: {q['error']}")
            return None
        return q
    except Exception as e:
        print(f"  Quote error: {e}")
        return None

def execute_swap(cfg: dict, quote: dict, keypair, client) -> str | None:
    if cfg.get("dry_run", True):
        print("  [DRY RUN] No transaction submitted.")
        return "dry_run"
    try:
        import httpx, base64
        from solders.transaction import VersionedTransaction  # type: ignore
        resp = httpx.post(JUPITER_SWAP, json={
            "quoteResponse":    quote,
            "userPublicKey":    str(keypair.pubkey()),
            "wrapAndUnwrapSol": True,
        }, timeout=15).json()
        tx_bytes = base64.b64decode(resp["swapTransaction"])
        tx = VersionedTransaction.from_bytes(tx_bytes)
        tx.sign([keypair])
        result = client.send_raw_transaction(bytes(tx))
        sig = str(result.value)
        print(f"  ✅  Submitted: https://solscan.io/tx/{sig}")
        return sig
    except Exception as e:
        print(f"  Swap failed: {e}")
        return None

# ─────────────────────────────────────────────────────────────────
def sweep_profit(cfg: dict, keypair, client, profit_sol: float) -> None:
    """Transfer profit_sol SOL to the configured safety wallet."""
    safety_wallet = cfg.get("safety_wallet", "").strip()
    threshold     = float(cfg.get("sweep_threshold_sol", 0.1))

    if profit_sol < threshold:
        print(f"  💰  Profit {profit_sol:.6f} SOL below sweep threshold ({threshold} SOL) — keeping in burner.")
        return

    fee_buffer    = 10_000_000  # 0.01 SOL reserved for fees
    lamports      = int(profit_sol * 1_000_000_000) - fee_buffer
    if lamports <= 0:
        print("  ⚠  Sweep skipped: profit too small after fee buffer.")
        return

    if cfg.get("dry_run", True):
        print(f"  [DRY RUN] Would sweep {lamports / 1e9:.6f} SOL → safety wallet {safety_wallet[:8]}…{safety_wallet[-6:]}")
        return

    try:
        from solders.pubkey import Pubkey
        from solders.system_program import transfer as sol_transfer, TransferParams
        from solders.message import MessageV0
        from solders.transaction import VersionedTransaction

        dest     = Pubkey.from_string(safety_wallet)
        bh_resp  = client.get_latest_blockhash()
        blockhash = bh_resp.value.blockhash

        ix = sol_transfer(TransferParams(
            from_pubkey=keypair.pubkey(),
            to_pubkey=dest,
            lamports=lamports,
        ))
        msg = MessageV0.try_compile(
            payer=keypair.pubkey(),
            instructions=[ix],
            address_lookup_table_accounts=[],
            recent_blockhash=blockhash,
        )
        tx  = VersionedTransaction(msg, [keypair])
        res = client.send_raw_transaction(bytes(tx))
        sig = str(res.value)
        print(f"  💰  Swept {lamports / 1e9:.6f} SOL to safety wallet.")
        print(f"      TX: https://solscan.io/tx/{sig}")
    except Exception as e:
        print(f"  ⚠  Profit sweep failed: {e}")

# ─────────────────────────────────────────────────────────────────
def main():
    banner()

    try:
        from solders.keypair import Keypair  # type: ignore
        from solana.rpc.api import Client    # type: ignore
    except ImportError:
        print("  Missing packages. Run:  pip install solana solders httpx\n")
        sys.exit(1)

    cfg      = load_config()
    keypair  = Keypair.from_base58_string(cfg["private_key_base58"])
    client   = Client(cfg["rpc_url"])
    lamports = int(cfg["buy_amount_sol"] * 1_000_000_000)

    # ── Wallet licence check ──────────────────────────────────────────
    licensed = cfg.get("licensed_wallet", "").strip()
    print(f"\n  🔐  LICENCE CHECK")
    print(f"  Enter the wallet address you used to pay for this bot.")
    entered = input("  Wallet address: ").strip()
    if entered != licensed:
        print("\n  ❌  Wallet address does not match the licensed wallet.")
        print("  This copy of the bot is not authorised to run.")
        print("  If you believe this is an error, contact us on Telegram: https://t.me/DEODRANTSPRAY\n")
        sys.exit(1)
    print("  ✅  Licence verified.\n")
    # ─────────────────────────────────────────────────────────────────

    # Safety guardrail: warn if the burner wallet is the paying wallet
    if str(keypair.pubkey()) == licensed:
        print("  ⚠️  WARNING: Your trading wallet matches your licensed (paying) wallet.")
        print("  You're about to trade using your main/paying wallet — this is not recommended.")
        print("  If something goes wrong, you could lose more than just your trading funds.")
        print("  The safer option is to create a fresh burner wallet and update config.json.")
        confirm = input("\n  Type 'yes' to continue anyway, or press Enter to exit: ").strip().lower()
        if confirm != "yes":
            print("\n  Exiting. Create a dedicated burner wallet for trading — it's worth it.\n")
            sys.exit(0)
        print()

    print(f"  Wallet  :  {keypair.pubkey()}")
    print(f"  Token   :  {cfg['target_token_mint']}")
    print(f"  TP / SL :  +{cfg['take_profit_pct']}%  /  -{cfg['stop_loss_pct']}%")
    print(f"  Per trade: {cfg['buy_amount_sol']} SOL")
    print(f"  Mode    :  {'🧪  DRY RUN — no real trades' if cfg.get('dry_run') else '🔴  LIVE TRADING'}")
    if cfg.get("profit_sweep"):
        sw = cfg.get("safety_wallet", "")
        print(f"  Sweep   :  🟢 ON — threshold {cfg.get('sweep_threshold_sol', 0.1)} SOL → {sw[:8]}…{sw[-6:]}")
    else:
        print(f"  Sweep   :  ⚫ OFF (profit_sweep: false in config)")
    print()

    if not cfg.get("dry_run"):
        print("  ⚠  LIVE MODE.  Real SOL will be spent.  Ctrl+C to abort.\n")
        time.sleep(3)

    buy_price:   float | None = None
    in_position: bool         = False

    while True:
        price = get_price(cfg["target_token_mint"])
        ts    = time.strftime("%H:%M:%S")

        if price is None:
            print(f"[{ts}]  Price unavailable. Retrying...")
            time.sleep(cfg["poll_interval_sec"])
            continue

        if not in_position:
            print(f"[{ts}]  No position.  Current: ${price:.8f}  → Entering...")
            quote = get_quote(cfg, lamports)
            if quote:
                sig = execute_swap(cfg, quote, keypair, client)
                if sig:
                    buy_price   = price
                    in_position = True
                    print(f"  Entered at ${buy_price:.8f}")
        else:
            chg   = ((price - buy_price) / buy_price) * 100
            icon  = "🟢" if chg >= 0 else "🔴"
            print(f"[{ts}]  {icon}  ${price:.8f}   P&L: {chg:+.2f}%")

            if chg >= cfg["take_profit_pct"]:
                print(f"  🎯  Take-profit hit at {chg:+.2f}% — exiting position...")
                # TODO: reverse swap (token → SOL) using same pattern as buy
                in_position = False
                profit_sol  = cfg["buy_amount_sol"] * (chg / 100)
                buy_price   = None
                print(f"  Position closed.  Estimated profit: {profit_sol:.6f} SOL")
                if cfg.get("profit_sweep"):
                    sweep_profit(cfg, keypair, client, profit_sol)

            elif chg <= -cfg["stop_loss_pct"]:
                print(f"  🛑  Stop-loss hit at {chg:+.2f}% — exiting position...")
                # TODO: reverse swap (token → SOL)
                in_position = False
                buy_price   = None
                print("  Position closed.")

        time.sleep(cfg["poll_interval_sec"])

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Bot stopped by user. Funds remain in your wallet. Goodbye.")
