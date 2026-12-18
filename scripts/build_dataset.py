"""Deterministic synthetic benchmark; issue groups are kept together when splitting."""
import csv, itertools
from pathlib import Path
SCENARIOS={
'billing':['Invoice shows an unexpected fee','Charged twice for one order','Refund has not reached my bank','Payment gateway rejected my card','Download a tax receipt','Bank transfer is missing','Voucher discount was not applied','Wrong currency on billing statement','Payment pending after checkout','Request a corrected invoice','Refund credited to wrong account','Card authorization still on hold'],
'technical':['Mobile application crashes on launch','Website displays a blank screen','API returns a timeout','Export button does not respond','Dashboard loads outdated information','File upload fails unexpectedly','Notifications are not arriving','Application freezes during checkout','Search results are empty','Unable to install the latest update','Browser shows a network error','Reports display incorrect dates'],
'account':['Forgot my login password','Need to update registered email','Verification message never arrived','Cannot change my profile photo','Account locked after several attempts','Merge two duplicate accounts','Request account deletion','Change mobile phone number','Username is not recognized','Unable to reset password','Profile settings do not save','Email confirmation link expired'],
'delivery':['Parcel has not arrived','Tracking number is invalid','Order delivered to incorrect address','Package arrived damaged','Missing item from shipment','Request a different delivery date','Delivery partner could not locate me','Shipment is marked delivered but missing','International order held at customs','Need to change the shipping address','Courier pickup was cancelled','Order stuck in transit'],
'subscription':['Cancel my monthly subscription','Upgrade to annual plan','Trial period has expired','Downgrade premium membership','Renewal date is incorrect','Cannot access premium benefits','Pause my membership temporarily','Plan renewed without reminder','Subscription discount disappeared','Switch seats in team plan','Unable to activate trial','Need renewal confirmation'],
'security':['Unknown device signed into my account','Received suspicious verification messages','Unexpected password reset notification','Possible account takeover','Report a phishing email','Unauthorized transaction on my account','Personal data exposed in a message','Remove an unfamiliar active session','Two factor authentication stopped working','Suspicious link sent by unknown sender','Someone changed my account recovery details','Report a vulnerability in the website']
}
URGENCY={'low':['There is no rush; I can wait.','When convenient, please advise.'],'medium':['I need assistance by tomorrow.','Please help me soon.'],'high':['Urgent: I cannot continue my work.','This must be investigated immediately.']}
TONE={'positive':['Thank you for the excellent support so far.','I appreciate your assistance.'],'neutral':['I am requesting an update.','Please provide the next steps.'],'negative':['I am very frustrated with this situation.','This experience has been disappointing.']}
root=Path(__file__).resolve().parents[1]
with (root/'data/tickets.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f);w.writerow(['text','category','priority','sentiment','group'])
    for category,issues in SCENARIOS.items():
        for i,issue in enumerate(issues):
            for (priority,urgency),(sentiment,tone),variant in itertools.product(URGENCY.items(),TONE.items(),range(2)):
                w.writerow([f'{issue}. {urgency[variant]} {tone[1-variant]}',category,priority,sentiment,f'{category}-{i}'])
