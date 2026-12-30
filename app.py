from flask import Flask, render_template, request
from compiler_core import Affan_tokenizer, build_symbol_table, Affan_Parser

app = Flask(__name__)


@app.route("/", methods=["GET", "POST"])
def index():
    source = ""
    tokens, lex_error, symbols, verdict = [], None, [], None
    if request.method == "POST":
        source = request.form.get("source", "").strip()
        if source:
            tokens, lex_error = Affan_tokenizer(source)
            if not lex_error:
                symbols = build_symbol_table(tokens)
                verdict = Affan_Parser(tokens, len(source)).parse()
    return render_template("index.html", source=source, tokens=tokens,
                           lex_error=lex_error, symbols=symbols, verdict=verdict)


if __name__ == "__main__":
    app.run(debug=False)
