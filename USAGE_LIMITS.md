# System Usage & Limits

This document tracks that daily limits of the third-party services used by AssetGuard.

## 📊 Current Usage (Recorded in DB)
*   **Emails Sent Today**: 0 (Note: Counter was reset with the database)
*   **Total Emails (Lifetime)**: 0

## 🚦 Strict Limits

### 1. SendGrid (Email Service)
*   **Tier**: Free
*   **Limit**: **100 emails / day**
*   **Reset**: daily (midnight UTC usually)
*   **Impact**: If you exceed this, emails will fail to send until tomorrow.

### 2. Alpha Vantage (Stock Data API)
*   **Tier**: Free
*   **Limit**: **25 requests / day**
*   **Impact**: If you exceed this, the app will stop updating prices.
*   **Cost Per Action**:
    *   Clicking **"Sync Prices"**: Uses **1 request per stock** in your watchlist.
    *   Running `python main.py`: Uses **1 request per stock**.

## 🛡️ Protections Implemented
*   **Rate Limit Detection**: The app monitors for the "Rate Limit" signal from Alpha Vantage. If detected, it **immediately stops** all checks to prevent wasting your key or getting banned.
*   **Smart Alerts**: Emails are only sent if the price *actually* crosses your threshold (Rise or Drop).

## 💡 Recommendation
To avoid hitting the 25 request/day limit:
*   Limit your watchlist to **1-2 active stocks**.
*   Only run the check **once or twice a day** (e.g., Morning and Closing Bell).
