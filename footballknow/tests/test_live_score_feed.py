from football.live_score_feed import overlay


def test_scores_match_both_opponents_competition_and_kickoff():
    row={'id':'123','league':'seriea','kickoff':'2026-12-06T14:00:00Z','state':'scheduled','teams':{
         'home':{'name':'Lazio','goals':None},'away':{'name':'Atalanta','goals':None}}}
    score={'league':'seriea','kickoff':row['kickoff'],'home':'Lazio','away':'Atalanta','homeGoals':2,'awayGoals':2,
           'started':True,'finished':False,'provisional':False,'state':'live','status':'进行中','clock':"49'",
           'scoreProvider':'365Scores','scoreSource':'https://www.365scores.com','scoreScope':'90分钟含补时',
           'scoreUpdatedAt':'2026-12-06T15:06:00Z'}
    updated=overlay([row],{'rows':[score]})[0]
    assert updated['teams']['home']['goals']==2 and updated['state']=='live' and updated['clock']=="49'"
    for change in ({'home':'Atalanta','away':'Lazio'},{'league':'epl'},{'kickoff':'2026-12-06T14:10:00Z'}):
        assert overlay([row],{'rows':[{**score,**change}]})==[row]
    assert overlay([row,row],{'rows':[score]})==[row,row]
    final={**updated,'finished':True,'state':'finished'}
    assert overlay([final],{'rows':[score]})==[final]
    newer={**updated,'scoreUpdatedAt':'2026-12-06T15:08:00Z'}
    assert overlay([newer],{'rows':[score]})==[newer]
    corrected={**score,'homeGoals':1,'scoreUpdatedAt':'2026-12-06T15:09:00Z'}
    assert overlay([newer],{'rows':[corrected]})[0]['teams']['home']['goals']==1
