from tempfile import TemporaryDirectory
from pathlib import Path
from base64 import b64encode
from hashlib import sha256
from dataclasses import replace
from PIL import Image
from generators.warehouse import generate
from validation.warehouse import decode,verify
def generate_proof(category,difficulty,seed):
 if category not in ('counting','spatial','chart','grid','pattern','maze') or difficulty not in (('expert',) if category=='maze' else ('easy','medium','hard')):raise ValueError('Unsupported category/difficulty')
 with TemporaryDirectory() as d:
  root=Path(d);t,b=generate(root,category,difficulty,seed);clean=replace(t,metadata={})
  def img(x):return b64encode((root/x.image).read_bytes()).decode()
  def sha(x):return sha256((root/x.image).read_bytes()).hexdigest()
  result=dict(id=t.id,question=t.question,answer=t.answer,decoded=decode(clean,root),valid=verify(clean,root),wrong_answer_rejected=not verify(replace(clean,answer='wrong'),root),wrong_question_rejected=not verify(replace(clean,question='Unrelated'),root),image=img(t),image_sha256=sha(t),seed=seed,category=category,difficulty=difficulty,counterfactual=dict(answer=b.answer,valid=verify(replace(b,metadata={}),root),image=img(b),image_sha256=sha(b)))
  Image.new('RGB',(640,480),'white').save(root/t.image);result['blank_rejected']=not verify(clean,root)
  return result
