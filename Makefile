# Makefile para compilar el reporte
MAIN   = main
LATEXMK = latexmk -pdf -interaction=nonstopmode -halt-on-error

.PHONY: all ver watch clean distclean

all: $(MAIN).pdf

$(MAIN).pdf: $(MAIN).tex $(wildcard secciones/*.tex) bibliografia.bib
	$(LATEXMK) $(MAIN).tex

# Abre el PDF
ver: $(MAIN).pdf
	xdg-open $(MAIN).pdf

# Recompila automáticamente al guardar cambios
watch:
	$(LATEXMK) -pvc $(MAIN).tex

# Borra archivos auxiliares (conserva el PDF)
clean:
	latexmk -c
	rm -f $(MAIN).bbl $(MAIN).run.xml

# Borra todo, incluido el PDF
distclean:
	latexmk -C
	rm -f $(MAIN).bbl $(MAIN).run.xml
