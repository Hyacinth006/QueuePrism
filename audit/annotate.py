"""Add attribution to an existing Wine report, without altering computed tables."""
from pathlib import Path
import sys
html=Path(sys.argv[1]).read_text(encoding='utf8')
note="""<p>Red and white wine share a simulated inspection queue. A target has a sensory grade of 5 or below. Five grouped folds produced the scores. Logistic is the baseline, Forest is the primary comparison, WithinRank changes only the score scale by wine type, and RoundedForest tests ties at one decimal.</p>
<p>Derived from <a href="https://doi.org/10.24432/C56S3T">Cortez et al., UCI Wine Quality (2009)</a> under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Binary labels, fitted predictions and simulated queues by QueuePrism.</p>"""
html=html.replace('Review queue audit','Wine Quality').replace('What changed in the review queue?','Wine Quality · Shared review capacity').replace('</header>','</header>'+note)
Path(sys.argv[2]).write_text(html,encoding='utf8')
