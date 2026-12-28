"""From the project root: python docs/build_overview.py [--collect].
Use --collect with project dependencies, then run without it with reportlab installed.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROOF = ROOT / 'evidence' / 'protocol.json'
if '--collect' in sys.argv:
    sys.path.insert(0, str(ROOT))
    from trustmesh.proof import check
    from trustmesh.runtime import Run
    report = {k:check(k) for k in ('review','team','dishonest','crash','cold','normal')}
    run = Run('bad-work').finish()
    report['recovery'] = [e['kind'] for e in run.events]
    report['drop'] = run.output['drop']/100
    PROOF.write_text(json.dumps(report, indent=2)+'\n',encoding='utf8')
    sys.exit()

from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor

proof = json.loads(PROOF.read_text())
study = json.loads((ROOT/'evidence'/'holdout.json').read_text())['overall']
review = dict(proof['review'])
assert review['Requester review']=='accepted'
assert review['Identity mismatch / Echo']=='invalid signature'
assert sum(v=='no completed audit' for k,v in proof['review'])==2
assert 'Rejected' in proof['recovery'] and 'Verified' in proof['recovery']
assert dict(proof['crash'])['Outcome']=='ACCEPTED'
assert dict(proof['dishonest'])['Verified net']=='Withheld'
W,H=A4
c=Canvas(str(ROOT/'TrustMesh.pdf'),pagesize=A4,invariant=True)
c.setTitle('TrustMesh | A network for accountable agents')
c.setAuthor('Nitin Ranjan Nag')
dark='#083B36';teal='#086D60';light='#E7F3ED';white='#FFFFFF';red='#AB402F';grey='#345854'

def box(x,y,w,h,color,r=0):
    c.setFillColor(HexColor(color))
    c.roundRect(x,H-y-h,w,h,r,stroke=0,fill=1)

def text(x,y,s,size=11,color=dark,bold=False,limit=None):
    font='Helvetica-Bold' if bold else 'Helvetica'
    assert c.stringWidth(s,font,size) <= (limit or W-x-20),s
    c.setFont(font,size)
    c.setFillColor(HexColor(color))
    c.drawString(x,H-y,s)

def heading(y,s):
    text(30,y,s,15,dark,True)

box(0,0,W,124,dark)
text(30,26,'DUMROO    /    PROBLEM 02                                      NITIN RANJAN NAG',10,'#B6EAC8',True)
text(28,64,'TrustMesh',34,white,True)
text(30,87,'An agent can sign an answer and still get it wrong.',13,white,True)
text(30,106,'TrustMesh finds a partner, checks the work and uses the outcome to choose the next team.',12,white)
heading(150,'Who can do the work?')
for i,(name,a,b) in enumerate([('Owners','Approve agent','public keys'),('Atlas','Selects by skill','and audit history'),('Analyst','Signs a result for','one assignment'),('Sentinel','Checks the rows','and signs a verdict')]):
    x=30+137*i
    box(x,163,123,70,light,9)
    text(x+9,183,name,13,teal,True)
    text(x+9,202,a,11,limit=111)
    text(x+9,217,b,11,limit=111)
    if i<3:text(x+124,204,'>',13,teal,True)
box(30,242,534,41,dark,6)
text(41,259,'PASS    Release the answer and log the audit. Only the requester can review it once.',11,white)
text(41,274,'FAIL     Exclude the owner, retry once with another analyst, then withhold on failure.',11,white)
heading(306,'Two contributors, one sales total')
team=dict(proof['team'])
for i,(label,k) in enumerate([('Till signs gross','gross'),('Returns signs refunds','refunds'),('Verified net','Verified net')]):
    x=30+184*i
    box(x,316,165,51,light,6)
    text(x+10,334,label,11,grey,True)
    text(x+10,355,'INR '+team[k][1:],15,teal,True)
    if i<2:text(x+169,349,['-','='][i],16,teal,True)
text(30,384,'A false refund total fails the row check. Only Returns loses trust and the net stays hidden.',11)
heading(410,'What happened in the attack tests?')
box(30,421,534,24,dark)
for x,s in zip([39,159,357],['Attack','Defence','Observed in the sample']):
    text(x,437,s,11,white,True)
for i,(a,b,d) in enumerate([
 ('Impersonation','Check the assigned public key','Echo’s signature failed.'),
 ('Fake reviews','Require an audited assignment','Both refused. No rating added.'),
 ('Bad work','Recompute against original rows',f"Retry verified an INR {proof['drop']:,.0f} drop.")]):
    y=445+26*i
    box(30,y,534,26,light if i%2==0 else '#F6F8F6')
    for x,s,w in zip([39,159,357],[a,b,d],[116,194,199]):
        text(x,y+17,s,10.7,dark,x==39,w)
heading(546,'Can a second agent repeat the same mistake?')
text(30,565,f"Verified answers across {study['cases']:,} matched synthetic cases per policy, with one retry.",11,grey)
for i,(label,key) in enumerate([('Change owner','owner'),('Prefer another feed','diverse')]):
    y=579+i*29
    text(30,y+14,label,11,dark,True)
    box(158,y,320,19,light,4)
    box(158,y,320*study[key]/study['cases'],19,grey if not i else teal,4)
    text(490,y+15,f"{study[key]:,}",13,dark,True)
text(30,647,f"{study['diverse']-study['owner']:,} more verified answers. Switching feeds can still skip a healthy analyst.",11,teal,True)
box(30,664,534,100,'#F4F0E8',8)
text(41,683,'Limits and development notes',12,dark,True)
text(41,701,'Owner approval is local to keep setup simple. Several approved owners can still collude.',10.8)
text(41,717,'The HTTP analyst is separate. Other roles share a process and trust the reference rows.',10.8)
text(41,736,'Codex helped implement, test and document the app. An early test rejected every review.',10.8)
text(41,752,'A signed requester review now passes. Sound provided narration. See AI_LOG.md.',10.8)
for x,label,url,w in [(30,'github.com/nagnitin/TrustMesh','https://github.com/nagnitin/TrustMesh',295),
                      (349,'Watch the 2:47 demo  >','https://raw.githubusercontent.com/nagnitin/TrustMesh/main/TrustMesh-Demo.mp4',215)]:
    box(x,782,w,35,teal,6)
    text(x+14,804,label,12,white,True)
    c.linkURL(url,(x,H-817,x+w,H-782),relative=0)
c.showPage()
c.save()
