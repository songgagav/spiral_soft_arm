from pathlib import Path
a=Path('assembly_arm_base_review')
s=(a/'slice48.py').read_text('utf8').replace('试配_v48','复核_v55').replace("sorted([f for f in (r/'制作/打印盘').rglob('*.3mf') if 'M3508_电机板' in f.name or (f.parent.name=='M2006' and f.name=='刚性_03.3mf')])","sorted((r/'制作').rglob('*.3mf'))")
exec(s)
