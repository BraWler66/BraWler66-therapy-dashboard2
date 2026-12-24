"""Try the emotion reader on its own:  python bert_test.py "some text" """

import asyncio
import sys

from services import bert_tagger_service


async def main():
    text = " ".join(sys.argv[1:]) or "I feel so lost and confused these days."
    await bert_tagger_service.load_model()
    tag, confidence = await bert_tagger_service.tag_with_confidence(text)
    print(f"{text}\n -> {tag or 'not sure'} ({confidence:.1%})")


if __name__ == "__main__":
    asyncio.run(main())
