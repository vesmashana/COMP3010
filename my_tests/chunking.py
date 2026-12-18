from core.ingestion import extract_text, chunk_text_enriched, tokenised_chunking
from core.config import settings 
from core.embeddings import _get_model
from core.token_utils import count_tokens

from pathlib import Path

FILES_DIR = Path(__file__).parent.parent / "training" / "sample-lab-docs"

#goals:
#test whether chunking is overflowing or at risk of overflowing the 512-limit
#read the chunks to gauge whether they are being chunked properly

def test_1(c, i, size):
    print("Chunk" + str(i) + " was too large.")
    print("Size: " + str(size))
    header = c.splitlines()[0]
    print("Header: " + header)
#observations: is not reliable evedn with 400,60 setting

def test_2(c, actual):
    estimate = count_tokens(c)
    print("Estimated size: " + str(estimate))
    print("Real size: " + str(actual))
#observations: the token count can be highly inaccurate - program should tokenise before chunking
#rather than guessing size

def test_3(c, tokens):
    header = c.splitlines()[0]
    header_size = len(tokens.encode(header, add_special_tokens=False))
    print("Header size: " + str(header_size))
#observations: header sizes tend to be far smaller than 112 and so are negligible

def main():
    #init bge tokeniser
    bge = _get_model()
    tokens = bge.tokenizer
    #double-check the limit:
    max_size = bge.max_seq_length 
    print("Maximum chunk size: " + str(max_size))

    #initial settings: 500 with 70 overlap

    #we know that there are several problematic factors:
    #500-token chunks are only 12 off of overflowing the embedder
    #tokens are estimated rather than going by actual size
    #headers are appended after chunks are created, their size not accounted for

    #first test: does changing it to 400,60 make it reliable?
    for path in sorted(FILES_DIR.iterdir()):
        if not path.is_file():
            continue
        #extract text
        text = extract_text(str(path))
        #chunk the text
        chunks = chunk_text_enriched(text, path.name)
        #new_method_chunks = tokenised_chunking(text)
        #Test 1: Measure each chunk to check if any are too large
        i = 0
        for c in chunks:
            encoded = tokens.encode(c)
            size = len(encoded)
            print("Chunk size:" + str(size))
            if size > max_size:
                #Test 1: does changing it to 400,60 make it reliable?
                test_1(c,i,size)
                #Test 2: Since we have found that it does not, check whether token approximation seems to be the problematic
                #area
                #test_2(c, size)
                #Test 3: Look at variance in header sizes to gauge whether the 400+60 window is acceptable, 
                #provided the program is altered to use actual size rather than estimates
                test_3(c, tokens)
            i += 1



        

if __name__ == "__main__":
    main()