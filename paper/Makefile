# LaTeX Makefile for paper compilation

MAIN = main
TEX = $(MAIN).tex
PDF = $(MAIN).pdf

.PHONY: all clean view

all: $(PDF)

$(PDF): $(TEX) sections/*.tex references.bib
	pdflatex $(TEX)
	bibtex $(MAIN)
	pdflatex $(TEX)
	pdflatex $(TEX)

clean:
	rm -f *.aux *.log *.out *.toc *.bbl *.blg *.fdb_latexmk *.fls *.synctex.gz

view: $(PDF)
	evince $(PDF) 2>/dev/null || xdg-open $(PDF) 2>/dev/null || open $(PDF) 2>/dev/null

