from pathlib import Path
out=Path(__file__).resolve().parents[1]
original=Path('/home/user/projects/private/the-traveler/mod-development/native-ui-probe/candidates/decision-lodge-v1/test-native.py')
ns={'__file__':str(original),'__name__':'fixedtest'}
exec(compile((out/'implementation/test-native.py').read_text(),str(original),'exec'),ns)
ns['SOURCE']=out/'source/planner_decision_diagnostic.ws'
ns['main']()
