"""Write the controller's MobiFlight configuration: `python -m panel.mobiflight`."""

from panel.mobiflight import files

for path, text in files().items():
    path.write_text(text)
    print(f'Wrote {path}')
