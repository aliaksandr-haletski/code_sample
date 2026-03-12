import json
import datetime
from openai import OpenAI
from typing import Optional

from server.core.celery.constants import OPENAI_MAPPING_CONTEXT
from server.main import settings


client = OpenAI(
  api_key=settings.OPENAI_API_KEY
)
context = OPENAI_MAPPING_CONTEXT


def main():
    start = datetime.datetime.now()
    user_text = """Hebrew Text: 'בְּרֵאשִׁית בָּרָא אֱלֹהִים'; English Text: 'In the beginning God created' """
    completion = client.chat.completions.create(
      model="gpt-4o-mini",
      store=True,
      messages=[
        {"role": "system", "content": context},
        { "role": "user", "content": user_text}
      ]
    )
    content: Optional[str] = completion.choices[0].message.content
    print(f"{content=}")
    print(f"{type(content)=}")
    data_dict = None
    if content and type(content):
      data_dict = json.loads(content)
      print(data_dict)

    end = datetime.datetime.now() - start
    if data_dict:
      print(f"mapper was created successfully. in {end.seconds}")


if __name__ == "__main__":
    main()
