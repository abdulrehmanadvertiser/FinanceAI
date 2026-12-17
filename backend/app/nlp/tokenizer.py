"""
Custom spaCy tokenizer for transaction SMS.

spaCy's default English tokenizer keeps "TID:412870563921" as ONE token, so
the NER model could never mark the ID alone. We add one infix rule that splits
a colon sitting between a letter and a digit:  "TID:4128..." -> "TID" ":" "4128..."

It is registered under the name "financeai_tokenizer.v1" so the training
config can use it. Any code that LOADS the trained model must import this
module first (the backend does this in ner_extractor.py).
"""
import spacy
from spacy.util import compile_infix_regex, registry

EXTRA_INFIXES = [
    r"(?<=[A-Za-z]):(?=\d)",      # TID:4128  -> TID : 4128
]


@registry.tokenizers("financeai_tokenizer.v1")
def create_financeai_tokenizer():
    def create_tokenizer(nlp):
        tokenizer = registry.tokenizers.get("spacy.Tokenizer.v1")()(nlp)
        infixes = list(nlp.Defaults.infixes) + EXTRA_INFIXES
        tokenizer.infix_finditer = compile_infix_regex(infixes).finditer
        return tokenizer
    return create_tokenizer


def blank_nlp():
    """A blank English pipeline that uses our tokenizer."""
    nlp = spacy.blank("en")
    nlp.tokenizer = create_financeai_tokenizer()(nlp)
    return nlp
