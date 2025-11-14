# Twilio SMS Alert Setup Guide

This guide explains how to configure Twilio SMS alerts for your event dashboard.

## Prerequisites

1. **Install Twilio package:**
   ```bash
   pip install twilio>=8.0.0
   ```

2. **Get Twilio Account:**
   - Sign up at https://www.twilio.com (free trial available)
   - Get your Account SID and Auth Token from https://www.twilio.com/console
   - Get a Twilio phone number (free trial numbers available)

## Configuration Steps

### Step 1: Configure Event in Django Admin

1. Go to Django Admin → Events
2. Select your event
3. Scroll to the **"SMS Alerts (Twilio)"** section
4. Fill in the following fields:

   - **Enable SMS Alerts**: Check this box to enable SMS alerts
   - **Twilio SID**: Your Twilio Account SID (starts with "AC...")
   - **Twilio Auth Token**: Your Twilio Auth Token
   - **Twilio From Number**: Your Twilio phone number (format: +1234567890)
   - **Twilio To Number**: Recipient phone number for alerts (format: +1234567890)

5. Click **Save**

### Step 2: What to Fill in Each Field

#### Twilio SID (Account SID)
- Found in: https://www.twilio.com/console
- Format: `ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx`
- Example: `AC1234567890abcdef1234567890abcdef`

#### Twilio Auth Token
- Found in: https://www.twilio.com/console
- Click "Show" to reveal the token
- Format: `xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx`
- Example: `1234567890abcdef1234567890abcdef`

#### Twilio From Number (Your Twilio Phone Number)
- Found in: https://www.twilio.com/console/phone-numbers/incoming
- Format: Must include country code with `+` prefix
- Examples:
  - US: `+15551234567`
  - India: `+919876543210`
  - UK: `+447911123456`

#### Twilio To Number (Recipient Phone Number)
- The phone number that will receive alert SMS
- Format: Must include country code with `+` prefix
- Examples:
  - US: `+15559876543`
  - India: `+919876543210`
  - UK: `+447911123456`

## How It Works

SMS alerts are automatically sent when:

1. **Threshold Breach**: Crowd count exceeds the threshold value
2. **Population Increase**: More than 20% increase in population detected
3. **Area Density Increase**: More than 30% increase in crowd density in specific areas

### Alert Cooldown

- SMS alerts have a **5-minute cooldown** per event
- This prevents spam if multiple alerts are triggered quickly
- Only the first alert in a 5-minute window will send an SMS

## Example SMS Messages

### Threshold Breach Alert:
```
🚨 ALERT: Summer Music Festival

Crowd count (250) exceeds threshold (200)

Location: Central Park
Time: 2024-07-15 18:30
```

### Population Increase Alert:
```
⚠️ ALERT: Summer Music Festival

Significant population increase detected: 25.5% increase (120 → 150)

Location: Central Park
```

## Troubleshooting

### SMS Not Sending?

1. **Check Twilio credentials are correct:**
   - Verify SID and Auth Token in Twilio Console
   - Ensure phone numbers include country code with `+`

2. **Check Django logs:**
   - Look for error messages in Django logs
   - Common errors:
     - "Invalid phone number format" → Add country code
     - "Authentication failed" → Check SID and Auth Token
     - "Unverified number" → Verify recipient number in Twilio (free trial)

3. **Free Trial Limitations:**
   - Twilio free trial can only send SMS to verified numbers
   - Verify numbers at: https://www.twilio.com/console/phone-numbers/verified

4. **Check Enable SMS Alerts:**
   - Make sure "Enable SMS Alerts" checkbox is checked in admin

### Testing

To test SMS alerts:
1. Set a low threshold (e.g., 10 people)
2. Ensure your crowd count exceeds the threshold
3. Check your phone for the SMS alert
4. Check Django logs for confirmation

## Security Notes

- **Never commit Twilio credentials to version control**
- Store credentials securely in Django admin (not in code)
- Consider using environment variables for production
- Rotate Auth Token if compromised

## Support

- Twilio Documentation: https://www.twilio.com/docs
- Twilio Console: https://www.twilio.com/console
- Twilio Support: https://support.twilio.com

