from pathlib import Path
a=Path('assembly_arm_base_review')
s=(a/'plate48.py').read_text('utf8').replace('from clip48 import *',"from cache52 import *\nD=R/'试配_v52'").replace('试配_v46','试配_v51').replace(",'M3508_1000mm'","").replace("src/'02_电机模块'/cfg[:5]","src/'01_通用'").replace('刚性_03','刚性_05').replace("if '电气仓' in n or '电机板' in n:","if '底盖' in n:").replace("k='v24_central_electronics_canister' if '电气仓' in n else 'motor_plate_split_'+n[-1]","k='v25_bottom_lid_with_M28_recess'").replace("D/(k+'.brep')","D/'lid.brep'")
exec(s)
s=(a/'slice48.py').read_text('utf8').replace('试配_v48','试配_v52').replace("sorted([f for f in (r/'制作/打印盘').rglob('*.3mf') if 'M3508_电机板' in f.name or (f.parent.name=='M2006' and f.name=='刚性_03.3mf')])","sorted((r/'制作').rglob('*.3mf'))").replace("if True:","if 'TPU' in str(f) or '燕尾' in str(f) or '电机板' in str(f) or '刚性_03' in str(f) or '刚性_05' in str(f) or '试片' in str(f):")
exec(s)
