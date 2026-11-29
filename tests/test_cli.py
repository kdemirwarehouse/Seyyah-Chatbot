from seyyah.cli import main


def test_stats_and_ask(capsys):
    assert main(["stats"]) == 0
    assert "kayıt" in capsys.readouterr().out
    assert main(["ask", "Harput kalesi"]) == 0
    out = capsys.readouterr().out
    assert "Harput Kalesi" in out and "Kaynaklar:" in out


def test_eval_prints_table(capsys):
    assert main(["eval", "--file", "eval/qa.json"]) == 0
    out = capsys.readouterr().out
    assert "hit@1" in out and "niyet" in out
