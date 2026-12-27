from pathlib import Path
a=Path('assembly_arm_base_review')
s=(a/'slice43.py').read_text('utf-8-sig').replace("r=Path('首件优化_v43')","r=Path('试配_v52')").replace("r/'slicer'","Path('首件优化_v43/slicer')").replace("r/'制作/打印盘'","r/'制作'").replace("if '横放' in f.name:cmd+=['--support-material','--brim-width','3']","if any(x in str(f) for x in ['TPU','燕尾','电机板','刚性_03','刚性_05','试片']):cmd+=['--support-material']")
exec(s)
exec((a/'path43.py').read_text('utf-8-sig').replace('首件优化_v43','试配_v52'))
