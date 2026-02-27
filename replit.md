# Telegram Forwarding Bot

## Features
- Login using Telegram Phone number and OTP.
- Automatically forward messages from one channel to another using your own account.
- Persistent session storage.

## How to use
1. Start the bot by sending `/start`.
2. Click on **লগইন (Login)** and provide your phone number and the OTP received on Telegram.
3. Once logged in, click on **স্টার্ট ফরোয়ার্ড (Start Forward)**.
4. Provide the source channel username and then the destination channel username.
5. Confirm with 'yes' to start forwarding.

## Technical Details
- Built with `python-telegram-bot` for the bot interface.
- Built with `Telethon` for the user account interaction.
- All credentials are hardcoded into the source as requested.
