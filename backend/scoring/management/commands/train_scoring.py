from pathlib import Path

from django.core.management.base import BaseCommand

from scoring.training import MODEL_FILE, train_and_save_model


class Command(BaseCommand):
    help = 'Antreneaza modelele de credit scoring si salveaza modelul mai bun.'

    def add_arguments(self, parser) -> None:
        parser.add_argument('--samples', type=int, default=3000)
        parser.add_argument('--seed', type=int, default=42)
        parser.add_argument('--output', type=Path, default=MODEL_FILE)

    def handle(self, *args, **options) -> None:
        summary = train_and_save_model(
            n_samples=options['samples'],
            seed=options['seed'],
            output_path=options['output'],
        )
        self.stdout.write('Comparatie modele pe setul de test:')
        for name, metrics in summary['metrics'].items():
            self.stdout.write(
                f'  {name:22s} | '
                f'acc={metrics["accuracy"]:.4f} | '
                f'roc_auc={metrics["roc_auc"]:.4f} | '
                f'prec={metrics["precision"]:.4f} | '
                f'rec={metrics["recall"]:.4f} | '
                f'f1={metrics["f1"]:.4f}'
            )
        self.stdout.write(
            self.style.SUCCESS(f'Model salvat: {summary["best_model"]} -> {summary["model_path"]}')
        )
