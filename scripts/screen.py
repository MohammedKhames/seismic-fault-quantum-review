"""Title/abstract screening: apply logged decisions to the deduplicated records.
Strand A: every record decided by hand (decisions_A.txt).
Strand B: rule-based first pass (keyword flags for review, security, no quantum model,
no learning, generic benchmark, domain), then every flagged-uncertain record and every
record whose title lacks a protocol domain term decided by hand (overrides_B.txt)."""
import pandas as pd, re, sys
DATE='2026-11-23'
SRC=sys.argv[1] if len(sys.argv)>1 else '.'
k=pd.read_csv(f'{SRC}/Deduplicated_Records_{DATE}.csv')
def load(fn):
    d={}
    for line in open(fn):
        if line.startswith('#') or not line.strip(): continue
        for it in line.strip().split(';'):
            n,c=it.split(); d[f'R{int(n):04d}']=c
    return d
A=load(f'{SRC}/decisions_A.txt'); OB=load(f'{SRC}/overrides_B.txt')

def rule_pass(k):
    """First-pass rules for strand B (keyword flags on title, abstract and keywords)."""
    b=k[k.strand=='B'].copy()
    ti=b.title.fillna('').str.lower(); ab=(b.abstract.fillna('')+' '+b.keywords.fillna('')).str.lower(); t=ti+' . '+ab
    PQC=r'qubit|quantum circuit|variational|parameteri[sz]ed quantum|parametri[sz]ed quantum|quantum kernel|quantum neural|\bqnn|qcnn|quantum convolution|quanvol|anneal|qsvm|qsvc|quantum support vector|pennylane|qiskit|\bvqc|quantum layer|hybrid quantum|quantum-classical|quantum classical|quantum machine learning|cirq|tensorflow quantum|d-wave|quantum feature map|quantum transfer|quantum processor|quantum hardware|quantum computer|quantum reservoir|quantum gan|qgan|quantum autoencoder|quantum classifier|quantum computing'
    LEARN=r'learning|neural|classif|segment|detect|recogni|predict|network|kernel|svm|regression|cluster|diagnos|estimat'
    IMG2=r'image|imaging|mri|\bct\b|x-?ray|x ray|radiograph|histopath|patholog|retin|fundus|dermoscop|skin|mammogra|ultrasound|remote sensing|satellite|hyperspectral|multispectral|\bsar\b|aerial|uav|drone|land cover|land use|seismic|segmentation|pixel|visual|vision|video|scan|microscop|tomograph|\bpet\b|lesion|tumou?r|camera|photo|defect|inspection|earth observation|leaf|plant disease|crop|fracture|spine|lung|brain|cancer|ocular|eye|face|facial|cell'
    DOM=r'medical|clinical|patient|disease|cancer|tumou?r|lesion|mri|\bct\b|x-?ray|radiolog|histopath|patholog|retin|skin|covid|pneumonia|alzheimer|brain|lung|breast|remote sensing|satellite|hyperspectral|multispectral|\bsar\b|earth observation|land|crop|plant|leaf|agricultur|industrial|defect|inspection|manufactur|seismic|geolog|traffic|vehicle|ship|aircraft|weather|cloud|flood|wildfire|forest|fruit|fish|wafer|steel|crack|concrete|bridge|astronom|galax|particle|jet|high energy|hep'
    GEN=r'mnist|cifar|fashion'
    SEC=r'encrypt|cryptograph|steganograph|watermark|key distribution|\bqkd\b|secure communication|authentication|blockchain'
    INS=r'quantum[- ]inspired|quantum[- ]behaved|qpso|quaternion|tensor network|matrix product state'
    REV=r'\breview\b|\bsurvey\b|overview|tutorial|perspective|roadmap|primer|introduction to|challenges and opportunities|bibliometric|future trends|state of the art|state-of-the-art'
    d=pd.Series('',index=b.index)
    d[(ti.str.contains(REV))|(b.doc_type=='review')]='X3'
    d[(d=='')&ti.str.contains(SEC)]='X8'
    d[(d=='')&~t.str.contains(PQC)]='X6'
    d[(d=='')&ti.str.contains(INS)&~ab.str.contains(r'qubit|quantum circuit|variational quantum|parameteri[sz]ed quantum|anneal|pennylane|qiskit')]='X6'
    d[(d=='')&~t.str.contains(LEARN)]='X7'
    d[(d=='')&~t.str.contains(IMG2)]='X5'
    d[(d=='')&t.str.contains(GEN)&~t.str.contains(DOM)]='X5g'
    ti=b.title.fillna('').str.lower(); ab=b.abstract.fillna('').str.lower(); t=ti+' . '+ab+' . '+b.keywords.fillna('').str.lower()
    def has(p,s=t): return s.str.contains(p,regex=True)
    MED=r'\bmri\b|magnetic resonance|\bct\b|computed tomograph|x-?ray|radiograph|histopath|patholog|tumou?r|cancer|lesion|retin|fundus|dermoscop|dermatolog|skin|melanoma|covid|pneumonia|alzheimer|dementia|parkinson|brain|lung|breast|mammogra|ultrasound|patient|clinical|medical|blood cell|leukemia|malaria|fracture|spine|vertebra|knee|osteo|cardi|polyp|dental|oral|thyroid|kidney|liver|prostate|glaucoma|\bpet\b|glioma|stroke|tubercul|ophthalm|radiolog|neuroimag|organ|hemorrhage|sclerosis|autism|adhd|fibroid|nail|ovar|pancrea|steatosis|gastro|nuclei|lymph|bone'
    RS=r'remote sens|satellite|sentinel|landsat|hyperspectral|multispectral|\bsar\b|synthetic aperture|earth observation|land cover|land use|lulc|aerial|\buav|drone|cloud detection|flood|wildfire|mangrove|urban|deforestation|oil spill|ndvi|radar sounder|eurosat|scene classification|tomosar|cyclone|typhoon|weather radar|forest'
    IND=r'defect|inspection|crack|manufactur|industrial|pcb|weld|casting|steel|concrete|wafer|railway|infrastructure|anomaly segmentation|mvtec|quality control|quality assurance|ultrasonic|thermoplastic|waste'
    SEIS=r'seismic|geophys|subsurface|ground penetrating|\bgpr\b|earthquake|building damage|post-disaster'
    OTH=r'leaf|plant disease|rice|fruit|pest|weed|face|facial|emotion|expression|vehicle|traffic sign|\bcar\b|bird|animal|astronom|galax|telescope|seti|asteroid|crater|high energy|particle|jet|collider|hep\b|food|handwrit|digit|steganal|fish|aqua|phytoplankton|bacteria|underwater|hazelnut|coffee|chilli|gourd|mango'
    SIG=r'\beeg\b|\becg\b|\bemg\b|gene expression|microarray|tabular|time[- ]series|audio|speech|sound|wireless|channel state|network traffic|intrusion|text|nlp|stock|financ|molecul|protein|drug'
    IMGW=r'image|imaging|images|scan|pixel|photo|segmentation|visual|vision|video|camera|microscop'
    d=d.copy()
    dom=pd.DataFrame({'MED':has(MED),'RS':has(RS),'IND':has(IND),'SEIS':has(SEIS),'OTH':has(OTH),'SIG':has(SIG),'IMG':has(IMGW)})
    proto=dom.MED|dom.RS|dom.IND|dom.SEIS
    m=(d=='')
    d[m&ti.str.contains(r'quantum[- ]inspired')]='XB2'
    m=(d=='')
    d[m&proto&dom.IMG]='I'
    d[m&~proto&dom.OTH&dom.IMG]='XB5'
    d[m&~proto&dom.SIG&~dom.IMG]='XB1'
    d[(d=='')]='U'
    return d

RB=rule_pass(k); RB.index=k.loc[RB.index,'record_id']
MAP={'X3':'X3','X8':'XB1','X5':'XB1','X5g':'XB3','X6':'XB2','X7':'XB4','XB1':'XB1','XB2':'XB2','XB5':'XB5','I':'I','U':'U'}
dec={}; how={}
for r in k.record_id:
    if r in A: dec[r]=A[r]; how[r]='manual'
    elif r in OB: dec[r]=OB[r]; how[r]='manual'
    else: dec[r]=MAP[RB.loc[r]]; how[r]='rule'
k['ta_decision']=k.record_id.map(dec); k['decided_by']=k.record_id.map(how)
# books and book chapters are not eligible publication types
bk=k.doc_type.str.lower().str.contains('book') & k.ta_decision.isin(['I','U'])
k.loc[bk,'ta_decision']='X4'
REASON={'I':'include','U':'unclear: decide on full text',
 'X1':'not fault interpretation in seismic reflection data','X2':'no deep learning (attributes, classical ML, clustering or quantum-inspired only)',
 'X3':'review, survey, overview or opinion','X4':'book or book chapter',
 'XB1':'not image or image-derived data (signals, tabular, communications, physics, chemistry)',
 'XB2':'no quantum model (quantum-inspired or classical only)',
 'XB3':'generic benchmark only (MNIST, CIFAR, Fashion-MNIST, cats/dogs, iris) or no application domain',
 'XB4':'no learned model (quantum optimization, inversion, reconstruction or hardware)',
 'XB5':'application domain outside protocol (faces, vehicles, plants, astronomy, particle physics, other)'}
k['ta_reason']=k.ta_decision.map(REASON)
k['to_full_text']=k.ta_decision.isin(['I','U'])
cols=['record_id','strand','ta_decision','ta_reason','decided_by','to_full_text','peer_reviewed','year','title','authors','venue','doc_type','doi','arxiv','found_in','abstract']
k[cols].to_csv(f'TA_Screening_{DATE}.csv',index=False)
k['S']=k.strand.replace({'A+B':'A'})
print(pd.crosstab(k.ta_decision,k.strand,margins=True))
print(pd.crosstab([k.to_full_text,k.peer_reviewed],k.strand,margins=True))
print(k.decided_by.value_counts())

# Amendment 5: strand B records passing title/abstract screening are split into
# "appraise" (pixel-level tasks, remote sensing or seismic, industrial inspection: full text)
# and "map" (other medical image classification: abstract-level mapping only).
t=(k.title.fillna('')+' '+k.abstract.fillna('')).str.lower()
near=t.str.contains(r'segment|pixel|dense|u-net|unet|detection map|change detection|remote sens|satellite|sentinel|hyperspectral|multispectral|\bsar\b|earth observation|aerial|uav|seismic|geophys|defect|crack|inspection|industrial|manufactur|wafer|weld')
k['ft_track']=''
k.loc[k.to_full_text&(k.strand!='B'),'ft_track']='full text'
k.loc[k.to_full_text&(k.strand=='B')&near,'ft_track']='full text'
k.loc[k.to_full_text&(k.strand=='B')&~near,'ft_track']='map from abstract'
k[cols+['ft_track']].to_csv(f'TA_Screening_{DATE}.csv',index=False)
print(pd.crosstab(k.ft_track,k.strand))
