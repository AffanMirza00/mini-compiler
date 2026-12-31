from flask import Flask, render_template, request
from compiler_core import Affan_tokenizer, build_symbol_table, Affan_Parser
from compiler_core import (first_follow, ll1_table, run_backend,
                           optimize, generate_target)

app = Flask(__name__)


@app.route("/", methods=["GET", "POST"])
def index():
    source = ""
    tokens, lex_error, symbols, verdict = [], None, [], None
    ll1, shift, tac, optimized, target = [], [], [], [], []
    want_opt = False
    if request.method == "POST":
        source = request.form.get("source", "").strip()
        want_opt = "optimize" in request.form
        if source:
            tokens, lex_error = Affan_tokenizer(source)
            if not lex_error:
                symbols = build_symbol_table(tokens)
                verdict = Affan_Parser(tokens, len(source)).parse()
                if verdict[0]:
                    ll1, shift, tac = run_backend(tokens)
                    if want_opt:
                        optimized = optimize(tac)
                    target = generate_target(optimized or tac)
    return render_template("index.html", source=source, tokens=tokens,
                           first_follow=first_follow(), table=ll1_table(),
                           ll1=ll1, shift=shift, tac=tac, optimized=optimized,
                           target=target, want_opt=want_opt,
                           lex_error=lex_error, symbols=symbols, verdict=verdict)


if __name__ == "__main__":
    app.run(debug=False)