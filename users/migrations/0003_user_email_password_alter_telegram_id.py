from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('users', '0002_user_accepted_terms_user_terms_accepted_date'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='email',
            field=models.EmailField(
                blank=True, max_length=254, null=True, unique=True, verbose_name='Email'
            ),
        ),
        migrations.AddField(
            model_name='user',
            name='password',
            field=models.CharField(default='!', max_length=128, verbose_name='password'),
            preserve_default=False,
        ),
        migrations.AlterField(
            model_name='user',
            name='telegram_id',
            field=models.PositiveBigIntegerField(
                blank=True, null=True, unique=True, verbose_name='Telegram ID'
            ),
        ),
    ]
