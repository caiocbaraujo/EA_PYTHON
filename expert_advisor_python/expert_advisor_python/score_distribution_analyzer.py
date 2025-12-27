"""
Score Distribution Analyzer
Analyzes the distribution of Score_Alta and Score_Baixa from EA_GLOBAL CSV files
and fits statistical distributions using Maximum Likelihood Estimation.
"""

import os
import sys
import glob
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from scipy.optimize import minimize
import warnings
warnings.filterwarnings('ignore')

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (14, 8)

# ============================================================================
# GMOL DISTRIBUTION IMPLEMENTATION
# ============================================================================

def G_lomax(x, tau, beta):
    """
    CDF da distribuição Lomax (Pareto Tipo II).
    G(x; tau, beta) = 1 - [beta / (beta + x)]^tau
    """
    x = np.asarray(x)
    if np.any(x < 0):
        return np.where(x < 0, 0.0, 1.0 - (beta / (beta + np.maximum(x, 0))) ** tau)
    survival_lomax = (beta / (beta + x)) ** tau
    return 1.0 - survival_lomax

def g_lomax(x, tau, beta):
    """
    PDF da distribuição Lomax.
    g(x; tau, beta) = tau * beta^tau / (beta + x)^(tau + 1)
    """
    x = np.asarray(x)
    result = np.zeros_like(x, dtype=float)
    mask = x > 0
    if np.any(mask):
        numerator = tau * (beta ** tau)
        denominator = (beta + x[mask]) ** (tau + 1)
        result[mask] = numerator / denominator
    return result

def GMOL_pdf(x, alpha, lmbda, tau, beta):
    """
    PDF da distribuição GMOL.
    Baseado na Equação (4) do paper GMOL.
    """
    x = np.asarray(x)
    result = np.zeros_like(x, dtype=float)
    mask = x > 0
    
    if not np.any(mask):
        return result
    
    # Validação de parâmetros
    if not (0 < alpha <= 1 and 0 <= lmbda <= 1 and tau > 0 and beta > 0):
        return np.full_like(x, np.nan)
    
    x_positive = x[mask]
    G = G_lomax(x_positive, tau, beta)
    g = g_lomax(x_positive, tau, beta)
    
    # Componentes do numerador
    C1 = (1.0 - alpha) * (1.0 - lmbda) * (G ** 2)
    C2 = 2.0 * alpha * (1.0 - lmbda) * G
    C3 = alpha * lmbda
    
    # Numerador e denominador
    numerator = C1 + C2 + C3
    denominator = (alpha + (1.0 - alpha) * G) ** 2
    
    # PDF = g(x) * [numerador / denominador]
    result[mask] = g * (numerator / denominator)
    
    return result

def GMOL_cdf(x, alpha, lmbda, tau, beta):
    """
    CDF da distribuição GMOL.
    F(x) = [lambda*G(x) + (1 - lambda)*G(x)^2] / [alpha + (1 - alpha)*G(x)]
    """
    x = np.asarray(x)
    result = np.zeros_like(x, dtype=float)
    mask = x > 0
    
    if not np.any(mask):
        return result
    
    # Validação de parâmetros
    if not (0 < alpha <= 1 and 0 <= lmbda <= 1 and tau > 0 and beta > 0):
        return np.full_like(x, np.nan)
    
    x_positive = x[mask]
    G = G_lomax(x_positive, tau, beta)
    
    numerator = lmbda * G + (1.0 - lmbda) * (G ** 2)
    denominator = alpha + (1.0 - alpha) * G
    
    result[mask] = numerator / denominator
    
    return result

def GMOL_logpdf(x, alpha, lmbda, tau, beta):
    """
    Log-PDF da distribuição GMOL para uso em máxima verossimilhança.
    Calcula log(f(x)) diretamente para estabilidade numérica.
    """
    x = np.asarray(x)
    # Ensure x > 0
    mask = x > 0
    result = np.full_like(x, -np.inf, dtype=float)
    
    if not np.any(mask):
        return result
        
    x_i = x[mask]
    
    # Validação de parâmetros (para evitar erros matemáticos)
    if not (0 < alpha <= 1 and 0 <= lmbda <= 1 and tau > 0 and beta > 0):
        return result # Retorna -inf
        
    # Termos baseados em Lomax
    # log(beta / (beta + x)) = log(beta) - log(beta + x)
    log_beta = np.log(beta)
    log_beta_x = np.log(beta + x_i)
    
    # G(x) calculation
    G_i = G_lomax(x_i, tau, beta)
    
    # Numerador interno do log: (1-alpha)(1-lambda)G^2 + 2alpha(1-lambda)G + alpha*lambda
    Num_interno = (1.0 - alpha) * (1.0 - lmbda) * (G_i ** 2) + \
                  2.0 * alpha * (1.0 - lmbda) * G_i + \
                  alpha * lmbda
    
    # Denominador interno do log: alpha + (1-alpha)G
    Den_interno = alpha + (1.0 - alpha) * G_i
    
    # Verificação de segurança para logs
    if np.any(Num_interno <= 0) or np.any(Den_interno <= 0):
        return result # Retorna -inf se inválido
        
    # Montagem da log-pdf:
    # log f(x) = log(tau) + tau*log(beta) - (tau+1)log(beta+x) + log(Num) - 2*log(Den)
    
    term1 = np.log(tau) + tau * log_beta
    term2 = np.log(Num_interno)
    term3 = -(tau + 1.0) * log_beta_x
    term4 = -2.0 * np.log(Den_interno)
    
    log_pdf = term1 + term2 + term3 + term4
    
    result[mask] = log_pdf
    return result

def GMOL_fit(data):
    """
    Ajusta a distribuição GMOL aos dados usando máxima verossimilhança.
    Retorna tupla de parâmetros (alpha, lmbda, tau, beta).
    """
    data = np.asarray(data)
    data_positive = data[data > 0]
    
    if len(data_positive) < 10:
        return None
    
    # Estimativas iniciais baseadas em momentos da Lomax
    try:
        # Tenta ajustar uma Lomax simples para ter bons chutes de tau e beta
        lomax_params = stats.lomax.fit(data_positive, floc=0)
        # scipy.stats.lomax params: c (tau), loc, scale (beta)
        tau_init = lomax_params[0]
        beta_init = lomax_params[2]
    except:
        tau_init = 2.0
        beta_init = np.mean(data_positive)
    
    # Valores iniciais para alpha e lambda
    alpha_init = 0.5
    lmbda_init = 0.5
    
    initial_params = np.array([alpha_init, lmbda_init, tau_init, beta_init])
    
    def neg_log_likelihood(params):
        """Função de log-verossimilhança negativa para minimização."""
        alpha, lmbda, tau, beta = params
        
        # Restrições de parâmetros rigorosas
        if not (1e-6 < alpha <= 1 and 0 <= lmbda <= 1 and tau > 1e-6 and beta > 1e-6):
            return np.inf
        
        # Calcula log-pdf para todos os pontos
        log_pdf_vals = GMOL_logpdf(data_positive, alpha, lmbda, tau, beta)
        
        # Se algum valor for -inf (PDF=0 ou erro), a verossimilhança é zero -> NLL infinito
        if np.any(np.isinf(log_pdf_vals)):
            return np.inf
            
        return -np.sum(log_pdf_vals)
    
    # Bounds para os parâmetros
    bounds = [
        (1e-6, 1.0),      # alpha: (0, 1]
        (0.0, 1.0),       # lmbda: [0, 1]
        (1e-6, None),     # tau: (0, inf)
        (1e-6, None)      # beta: (0, inf)
    ]
    
    # Otimização
    try:
        result = minimize(
            neg_log_likelihood,
            initial_params,
            method='L-BFGS-B',
            bounds=bounds,
            options={'maxiter': 2000, 'ftol': 1e-9}
        )
        
        if result.success:
            return tuple(result.x)
        else:
            return None
    except Exception:
        return None

# Classe wrapper para compatibilidade com scipy.stats
class GMOLDistribution:
    """
    Wrapper para a distribuição GMOL compatível com scipy.stats.
    """
    def __init__(self, alpha, lmbda, tau, beta):
        self.alpha = alpha
        self.lmbda = lmbda
        self.tau = tau
        self.beta = beta
    
    def pdf(self, x):
        return GMOL_pdf(x, self.alpha, self.lmbda, self.tau, self.beta)
    
    def logpdf(self, x):
        return GMOL_logpdf(x, self.alpha, self.lmbda, self.tau, self.beta)
    
    def cdf(self, x):
        return GMOL_cdf(x, self.alpha, self.lmbda, self.tau, self.beta)
    
    def fit(self, data):
        """Método fit para compatibilidade."""
        params = GMOL_fit(data)
        if params:
            return params
        else:
            raise ValueError("Failed to fit GMOL distribution")

# ============================================================================
# DATA LOADING
# ============================================================================

def find_metalogs_folder():
    """
    Search for metalogs folder starting from current directory and going up.
    """
    current_dir = os.path.abspath(os.getcwd())
    max_depth = 5
    
    for depth in range(max_depth):
        metalogs_path = os.path.join(current_dir, "metalogs")
        if os.path.exists(metalogs_path) and os.path.isdir(metalogs_path):
            print(f"✓ Found metalogs folder: {metalogs_path}")
            return metalogs_path
        
        parent_dir = os.path.dirname(current_dir)
        if parent_dir == current_dir:
            break
        current_dir = parent_dir
    
    # Check script directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(script_dir)
    metalogs_path = os.path.join(parent_dir, "metalogs")
    if os.path.exists(metalogs_path) and os.path.isdir(metalogs_path):
        print(f"✓ Found metalogs folder: {metalogs_path}")
        return metalogs_path
    
    raise FileNotFoundError("Could not find metalogs folder.")


def load_score_data(metalogs_path):
    """
    Load all EA_GLOBAL CSV files and extract Score_Alta and Score_Baixa.
    """
    print(f"\nLoading score data from: {metalogs_path}")
    
    pattern = os.path.join(metalogs_path, "EA_GLOBAL_*.csv")
    files = glob.glob(pattern)
    
    if not files:
        raise FileNotFoundError(f"No EA_GLOBAL_*.csv files found in {metalogs_path}")
    
    print(f"  Found {len(files)} EA_GLOBAL files")
    
    all_scores = []
    
    for file in sorted(files):
        try:
            df = pd.read_csv(file, sep=';', parse_dates=['DataHora'])
            
            # Extract scores (only non-null values)
            scores_alta = df['Score_Alta'].dropna().tolist()
            scores_baixa = df['Score_Baixa'].dropna().tolist()
            
            all_scores.extend(scores_alta)
            all_scores.extend(scores_baixa)
            
            print(f"  ✓ {os.path.basename(file)}: {len(scores_alta) + len(scores_baixa)} scores")
            
        except Exception as e:
            print(f"  ⚠ Error loading {os.path.basename(file)}: {e}")
    
    scores_array = np.array(all_scores)
    
    # Remove any invalid values
    scores_array = scores_array[np.isfinite(scores_array)]
    scores_array = scores_array[scores_array >= 0]  # Scores should be non-negative
    
    print(f"\n✓ Total scores loaded: {len(scores_array):,}")
    print(f"  Score range: {scores_array.min():.2f} to {scores_array.max():.2f}")
    print(f"  Mean: {scores_array.mean():.2f}")
    print(f"  Std: {scores_array.std():.2f}")
    print(f"  Median: {np.median(scores_array):.2f}")
    
    return scores_array


# ============================================================================
# DISTRIBUTION FITTING
# ============================================================================

def fit_distributions(data):
    """
    Fit multiple distributions to the data using Maximum Likelihood Estimation.
    Returns dictionary with fitted distributions and their parameters.
    """
    print("\n" + "="*70)
    print("FITTING DISTRIBUTIONS (Maximum Likelihood Estimation)")
    print("="*70)
    
    distributions = {}
    
    # List of distributions to try
    dists_to_fit = [
        ('normal', stats.norm),
        ('lognormal', stats.lognorm),
        ('gamma', stats.gamma),
        ('beta', stats.beta),
        ('betaprime', stats.betaprime),
        ('weibull', stats.weibull_min),
        ('exponential', stats.expon),
        ('lomax', stats.lomax),
        ('chisquared', stats.chi2),  # Chi-squared distribution
        ('fsnedecor', stats.f),  # F-Snedecor (F-distribution)
        ('gompertz', stats.gompertz),  # Gompertz distribution
        ('gmol', 'gmol'),  # GMOL distribution (custom)
    ]
    
    # Ensure data is positive for distributions that require it
    data_positive = data[data > 0]
    
    for dist_name, dist_class in dists_to_fit:
        try:
            if dist_name == 'gmol':
                # GMOL distribution (custom implementation)
                if len(data_positive) < 10:
                    print(f"  ⚠ {dist_name:12s}: Insufficient positive data (need at least 10)")
                    continue
                print(f"  → Fitting GMOL distribution...")
                params = GMOL_fit(data_positive)
                if params is None:
                    print(f"  ✗ {dist_name:12s}: Failed to fit GMOL - optimization failed")
                    continue
                # Create GMOL distribution object
                gmol_dist = GMOLDistribution(*params)
                distributions[dist_name] = {
                    'dist': gmol_dist,
                    'params': params,
                    'data_normalized': False
                }
                # Calculate log-likelihood
                log_pdf_vals = gmol_dist.logpdf(data_positive)
                valid_log_pdf = log_pdf_vals[np.isfinite(log_pdf_vals)]
                if len(valid_log_pdf) == 0:
                    print(f"  ✗ {dist_name:12s}: Failed to calculate log-likelihood")
                    distributions.pop(dist_name)
                    continue
                log_likelihood = np.sum(valid_log_pdf)
                
                # Calculate AIC and BIC for GMOL
                n_params = len(params)
                n_samples = len(data)
                aic = 2 * n_params - 2 * log_likelihood
                bic = n_params * np.log(n_samples) - 2 * log_likelihood
                
                distributions[dist_name]['aic'] = aic
                distributions[dist_name]['bic'] = bic
                distributions[dist_name]['log_likelihood'] = log_likelihood
                
                print(f"  ✓ {dist_name:12s}: AIC={aic:10.2f}, BIC={bic:10.2f}, Params={params}")
                continue  # Skip the rest of the loop for GMOL
            elif dist_name == 'beta':
                # Beta distribution requires values in [0, 1]
                # Normalize data to [0, 1] range
                data_normalized = (data - data.min()) / (data.max() - data.min() + 1e-10)
                data_normalized = np.clip(data_normalized, 1e-6, 1 - 1e-6)  # Avoid exact 0 or 1
                params = dist_class.fit(data_normalized, floc=0, fscale=1)
                distributions[dist_name] = {
                    'dist': dist_class,
                    'params': params,
                    'data_normalized': True
                }
                log_likelihood = np.sum(dist_class.logpdf(data_normalized, *params))
            elif dist_name in ['lognormal', 'gamma', 'weibull_min', 'exponential', 'lomax', 'betaprime', 'chisquared', 'fsnedecor', 'gompertz']:
                # These require positive values
                if len(data_positive) < 10:
                    continue
                params = dist_class.fit(data_positive)
                distributions[dist_name] = {
                    'dist': dist_class,
                    'params': params,
                    'data_normalized': False
                }
                log_likelihood = np.sum(dist_class.logpdf(data_positive, *params))
            else:
                # Normal
                params = dist_class.fit(data)
                distributions[dist_name] = {
                    'dist': dist_class,
                    'params': params,
                    'data_normalized': False
                }
                log_likelihood = np.sum(dist_class.logpdf(data, *params))
            
            n_params = len(params)
            n_samples = len(data)
            aic = 2 * n_params - 2 * log_likelihood
            bic = n_params * np.log(n_samples) - 2 * log_likelihood
            
            distributions[dist_name]['aic'] = aic
            distributions[dist_name]['bic'] = bic
            distributions[dist_name]['log_likelihood'] = log_likelihood
            
            print(f"  ✓ {dist_name:12s}: AIC={aic:10.2f}, BIC={bic:10.2f}, Params={params}")
            
        except Exception as e:
            print(f"  ✗ {dist_name:12s}: Failed to fit - {e}")
            continue
    
    # Find best distribution (lowest AIC)
    if distributions:
        best_dist = min(distributions.items(), key=lambda x: x[1]['aic'])
        print(f"\n  🏆 Best distribution: {best_dist[0]} (AIC={best_dist[1]['aic']:.2f})")
    
    return distributions


def get_distribution_info(dist_name, dist_info, use_unicode=True):
    """
    Get human-readable information about distribution parameters.
    
    Args:
        dist_name: Name of the distribution
        dist_info: Dictionary with distribution info
        use_unicode: If True, use Greek letters (μ, σ, α, β, λ). If False, use ASCII (mu, sigma, alpha, beta, lambda)
    """
    dist = dist_info['dist']
    params = dist_info['params']
    
    if dist_name == 'normal':
        if use_unicode:
            return f"μ={params[0]:.4f}, σ={params[1]:.4f}"
        else:
            return f"mu={params[0]:.4f}, sigma={params[1]:.4f}"
    elif dist_name == 'lognormal':
        return f"s={params[0]:.4f}, scale={params[2]:.4f}"
    elif dist_name == 'gamma':
        if use_unicode:
            return f"α={params[0]:.4f}, β={params[2]:.4f}"
        else:
            return f"alpha={params[0]:.4f}, beta={params[2]:.4f}"
    elif dist_name == 'beta':
        if use_unicode:
            return f"α={params[0]:.4f}, β={params[1]:.4f}"
        else:
            return f"alpha={params[0]:.4f}, beta={params[1]:.4f}"
    elif dist_name == 'weibull':
        return f"c={params[0]:.4f}, scale={params[2]:.4f}"
    elif dist_name == 'exponential':
        if use_unicode:
            return f"λ={1/params[1]:.4f}"
        else:
            return f"lambda={1/params[1]:.4f}"
    elif dist_name == 'lomax':
        if use_unicode:
            return f"c={params[0]:.4f}, scale={params[1]:.4f}"
        else:
            return f"c={params[0]:.4f}, scale={params[1]:.4f}"
    elif dist_name == 'betaprime':
        if use_unicode:
            return f"α={params[0]:.4f}, β={params[1]:.4f}, scale={params[2]:.4f}"
        else:
            return f"alpha={params[0]:.4f}, beta={params[1]:.4f}, scale={params[2]:.4f}"
    elif dist_name == 'chisquared':
        if use_unicode:
            return f"df={params[0]:.4f}"
        else:
            return f"df={params[0]:.4f}"
    elif dist_name == 'fsnedecor':
        if use_unicode:
            return f"dfn={params[0]:.4f}, dfd={params[1]:.4f}"
        else:
            return f"dfn={params[0]:.4f}, dfd={params[1]:.4f}"
    elif dist_name == 'gompertz':
        if use_unicode:
            return f"c={params[0]:.4f}, scale={params[2]:.4f}"
        else:
            return f"c={params[0]:.4f}, scale={params[2]:.4f}"
    elif dist_name == 'gmol':
        if use_unicode:
            return f"α={params[0]:.4f}, λ={params[1]:.4f}, τ={params[2]:.4f}, β={params[3]:.4f}"
        else:
            return f"alpha={params[0]:.4f}, lambda={params[1]:.4f}, tau={params[2]:.4f}, beta={params[3]:.4f}"
    else:
        return str(params)


# ============================================================================
# PLOTTING
# ============================================================================

def plot_distributions(data, distributions, output_dir):
    """
    Plot histogram of data with fitted distributions overlaid.
    """
    print("\n" + "="*70)
    print("GENERATING DISTRIBUTION PLOTS")
    print("="*70)
    
    os.makedirs(output_dir, exist_ok=True)
    
    # Create figure with subplots
    n_dists = len(distributions)
    n_cols = 3
    n_rows = (n_dists + n_cols - 1) // n_cols
    
    fig, axes = plt.subplots(n_rows, n_cols, figsize=(18, 6 * n_rows))
    if n_dists == 1:
        axes = [axes]
    else:
        axes = axes.flatten()
    
    # Plot histogram of actual data
    hist_data = data[data > 0] if len(data[data > 0]) > len(data) * 0.9 else data
    
    for idx, (dist_name, dist_info) in enumerate(distributions.items()):
        ax = axes[idx]
        
        # Plot histogram
        n_bins = min(50, int(np.sqrt(len(hist_data))))
        counts, bins, patches = ax.hist(hist_data, bins=n_bins, density=True, alpha=0.6, 
                                         color='skyblue', edgecolor='black', label='Observed Data')
        
        # Generate x values for PDF
        x_min, x_max = hist_data.min(), hist_data.max()
        x_range = x_max - x_min
        x = np.linspace(max(0, x_min - 0.1 * x_range), x_max + 0.1 * x_range, 1000)
        
        # Plot fitted distribution
        try:
            dist = dist_info['dist']
            params = dist_info['params']
            
            if dist_name == 'beta':
                # Beta: need to normalize x too
                x_normalized = (x - data.min()) / (data.max() - data.min() + 1e-10)
                x_normalized = np.clip(x_normalized, 1e-6, 1 - 1e-6)
                # Scale PDF back to original range
                pdf = dist.pdf(x_normalized, *params) / (data.max() - data.min() + 1e-10)
            elif dist_name == 'gmol':
                # GMOL: only plot for positive x
                x_positive = x[x > 0]
                pdf_positive = dist.pdf(x_positive)
                x = x_positive
                pdf = pdf_positive
            elif dist_name in ['lognormal', 'gamma', 'weibull_min', 'exponential', 'lomax', 'betaprime', 'chisquared', 'fsnedecor', 'gompertz']:
                # Only plot for positive x
                x_positive = x[x > 0]
                pdf_positive = dist.pdf(x_positive, *params)
                x = x_positive
                pdf = pdf_positive
            else:
                pdf = dist.pdf(x, *params)
            
            ax.plot(x, pdf, 'r-', lw=2, label=f'Fitted {dist_name}')
            
            # Add parameter info
            param_info = get_distribution_info(dist_name, dist_info)
            ax.text(0.05, 0.95, f"{dist_name.upper()}\n{param_info}\nAIC={dist_info['aic']:.2f}",
                   transform=ax.transAxes, verticalalignment='top',
                   bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8),
                   fontsize=9)
            
        except Exception as e:
            ax.text(0.5, 0.5, f"Error plotting {dist_name}:\n{str(e)}",
                   transform=ax.transAxes, ha='center', va='center')
        
        ax.set_xlabel('Score Value', fontsize=11)
        ax.set_ylabel('Density', fontsize=11)
        ax.set_title(f'{dist_name.capitalize()} Distribution Fit', fontsize=12, fontweight='bold')
        ax.legend(loc='best')
        ax.grid(True, alpha=0.3)
    
    # Hide unused subplots
    for idx in range(n_dists, len(axes)):
        axes[idx].axis('off')
    
    plt.tight_layout()
    output_file = os.path.join(output_dir, 'score_distribution_fits.png')
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"  ✓ Saved: {output_file}")
    plt.close()
    
    # Create summary plot with best distribution
    if distributions:
        best_dist_name = min(distributions.items(), key=lambda x: x[1]['aic'])[0]
        best_dist_info = distributions[best_dist_name]
        
        fig, ax = plt.subplots(figsize=(12, 7))
        
        # Histogram
        n_bins = min(50, int(np.sqrt(len(hist_data))))
        counts, bins, patches = ax.hist(hist_data, bins=n_bins, density=True, alpha=0.7,
                                        color='steelblue', edgecolor='black', linewidth=1.2,
                                        label='Observed Score Distribution')
        
        # Best fit
        dist = best_dist_info['dist']
        params = best_dist_info['params']
        x_min, x_max = hist_data.min(), hist_data.max()
        x_range = x_max - x_min
        x = np.linspace(max(0, x_min - 0.1 * x_range), x_max + 0.1 * x_range, 1000)
        
        try:
            if best_dist_name == 'beta':
                x_normalized = (x - data.min()) / (data.max() - data.min() + 1e-10)
                x_normalized = np.clip(x_normalized, 1e-6, 1 - 1e-6)
                pdf = dist.pdf(x_normalized, *params) / (data.max() - data.min() + 1e-10)
            elif best_dist_name == 'gmol':
                x_positive = x[x > 0]
                pdf_positive = dist.pdf(x_positive)
                x = x_positive
                pdf = pdf_positive
            elif best_dist_name in ['lognormal', 'gamma', 'weibull_min', 'exponential', 'lomax', 'betaprime', 'chisquared', 'fsnedecor', 'gompertz']:
                x_positive = x[x > 0]
                pdf_positive = dist.pdf(x_positive, *params)
                x = x_positive
                pdf = pdf_positive
            else:
                pdf = dist.pdf(x, *params)
            
            ax.plot(x, pdf, 'r-', lw=3, label=f'Best Fit: {best_dist_name.capitalize()}')
        except:
            pass
        
        # Statistics text box
        stats_text = f"""Statistics:
Mean: {hist_data.mean():.4f}
Std: {hist_data.std():.4f}
Median: {np.median(hist_data):.4f}
Min: {hist_data.min():.4f}
Max: {hist_data.max():.4f}
Samples: {len(hist_data):,}

Best Distribution: {best_dist_name.upper()}
{get_distribution_info(best_dist_name, best_dist_info)}
AIC: {best_dist_info['aic']:.2f}
BIC: {best_dist_info['bic']:.2f}
Log-Likelihood: {best_dist_info['log_likelihood']:.2f}"""
        
        ax.text(0.02, 0.98, stats_text, transform=ax.transAxes,
               verticalalignment='top', fontsize=10,
               bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.9),
               family='monospace')
        
        ax.set_xlabel('Score Value', fontsize=13, fontweight='bold')
        ax.set_ylabel('Density', fontsize=13, fontweight='bold')
        ax.set_title('Score Distribution Analysis - Best Fit Model', fontsize=15, fontweight='bold')
        ax.legend(loc='upper right', fontsize=11)
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        output_file = os.path.join(output_dir, 'score_distribution_best_fit.png')
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        print(f"  ✓ Saved: {output_file}")
        plt.close()


def plot_distribution_comparison(data, distributions, output_dir):
    """
    Plot comparison of all fitted distributions overlaid on the same histogram.
    """
    print("\n" + "="*70)
    print("GENERATING DISTRIBUTION COMPARISON PLOT")
    print("="*70)
    
    os.makedirs(output_dir, exist_ok=True)
    
    # Prepare data
    hist_data = data[data > 0] if len(data[data > 0]) > len(data) * 0.9 else data
    
    # Create figure
    fig, ax = plt.subplots(figsize=(14, 8))
    
    # Plot histogram
    n_bins = min(50, int(np.sqrt(len(hist_data))))
    counts, bins, patches = ax.hist(hist_data, bins=n_bins, density=True, alpha=0.5,
                                    color='lightgray', edgecolor='black', linewidth=1.2,
                                    label='Observed Data', zorder=1)
    
    # Generate x values for PDFs
    x_min, x_max = hist_data.min(), hist_data.max()
    x_range = x_max - x_min
    x = np.linspace(max(0, x_min - 0.1 * x_range), x_max + 0.1 * x_range, 1000)
    
    # Color palette for distributions
    colors = plt.cm.tab10(np.linspace(0, 1, len(distributions)))
    
    # Sort distributions by AIC (best first)
    sorted_dists = sorted(distributions.items(), key=lambda x: x[1]['aic'])
    
    # Plot each distribution
    for idx, (dist_name, dist_info) in enumerate(sorted_dists):
        try:
            dist = dist_info['dist']
            params = dist_info['params']
            color = colors[idx]
            
            # Calculate PDF
            if dist_name == 'beta':
                x_normalized = (x - data.min()) / (data.max() - data.min() + 1e-10)
                x_normalized = np.clip(x_normalized, 1e-6, 1 - 1e-6)
                pdf = dist.pdf(x_normalized, *params) / (data.max() - data.min() + 1e-10)
                x_plot = x
            elif dist_name == 'gmol':
                # GMOL: only plot for positive x, no *params needed
                x_positive = x[x > 0]
                pdf_positive = dist.pdf(x_positive)
                x_plot = x_positive
                pdf = pdf_positive
            elif dist_name in ['lognormal', 'gamma', 'weibull_min', 'exponential', 'lomax', 'betaprime', 'chisquared', 'fsnedecor', 'gompertz']:
                x_positive = x[x > 0]
                pdf_positive = dist.pdf(x_positive, *params)
                x_plot = x_positive
                pdf = pdf_positive
            else:
                x_plot = x
                pdf = dist.pdf(x_plot, *params)
            
            # Line style: solid for best, dashed for others
            linestyle = '-' if idx == 0 else '--'
            linewidth = 2.5 if idx == 0 else 2.0
            
            # Label with AIC
            label = f"{dist_name.capitalize()} (AIC={dist_info['aic']:.2f})"
            if idx == 0:
                label += " [BEST]"
            
            ax.plot(x_plot, pdf, color=color, linestyle=linestyle, lw=linewidth,
                   label=label, zorder=2 + idx)
            
        except Exception as e:
            print(f"  ⚠ Warning: Could not plot {dist_name}: {e}")
            continue
    
    # Add statistics box
    stats_text = f"""Data Statistics:
Mean: {hist_data.mean():.4f}
Std: {hist_data.std():.4f}
Median: {np.median(hist_data):.4f}
Samples: {len(hist_data):,}

Distributions Fitted: {len(distributions)}"""
    
    ax.text(0.02, 0.98, stats_text, transform=ax.transAxes,
           verticalalignment='top', fontsize=10,
           bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.9),
           family='monospace')
    
    ax.set_xlabel('Score Value', fontsize=13, fontweight='bold')
    ax.set_ylabel('Density', fontsize=13, fontweight='bold')
    ax.set_title('Distribution Comparison - All Fitted Models', fontsize=15, fontweight='bold')
    ax.legend(loc='upper right', fontsize=9, framealpha=0.9)
    ax.grid(True, alpha=0.3, zorder=0)
    
    plt.tight_layout()
    output_file = os.path.join(output_dir, 'score_distribution_comparison.png')
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"  ✓ Saved: {output_file}")
    plt.close()


def save_distribution_report(data, distributions, output_dir):
    """
    Save detailed distribution analysis report to text file.
    """
    report_path = os.path.join(output_dir, 'score_distribution_report.txt')
    
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("="*70 + "\n")
        f.write("SCORE DISTRIBUTION ANALYSIS REPORT\n")
        f.write("="*70 + "\n\n")
        
        # Data statistics
        f.write("DATA STATISTICS\n")
        f.write("-"*70 + "\n")
        f.write(f"Total Samples: {len(data):,}\n")
        f.write(f"Mean: {data.mean():.4f}\n")
        f.write(f"Std: {data.std():.4f}\n")
        f.write(f"Median: {np.median(data):.4f}\n")
        f.write(f"Min: {data.min():.4f}\n")
        f.write(f"Max: {data.max():.4f}\n")
        f.write(f"25th Percentile: {np.percentile(data, 25):.4f}\n")
        f.write(f"75th Percentile: {np.percentile(data, 75):.4f}\n")
        f.write(f"Skewness: {stats.skew(data):.4f}\n")
        f.write(f"Kurtosis: {stats.kurtosis(data):.4f}\n\n")
        
        # Distribution fits
        f.write("DISTRIBUTION FITS (Maximum Likelihood Estimation)\n")
        f.write("-"*70 + "\n\n")
        
        # Sort by AIC
        sorted_dists = sorted(distributions.items(), key=lambda x: x[1]['aic'])
        
        for dist_name, dist_info in sorted_dists:
            f.write(f"{dist_name.upper()} Distribution:\n")
            f.write(f"  Parameters: {get_distribution_info(dist_name, dist_info, use_unicode=False)}\n")
            f.write(f"  AIC: {dist_info['aic']:.4f}\n")
            f.write(f"  BIC: {dist_info['bic']:.4f}\n")
            f.write(f"  Log-Likelihood: {dist_info['log_likelihood']:.4f}\n")
            f.write(f"  Raw Parameters: {dist_info['params']}\n\n")
        
        # Best distribution
        best_dist_name = sorted_dists[0][0]
        best_dist_info = sorted_dists[0][1]
        f.write("="*70 + "\n")
        f.write(f"BEST FITTING DISTRIBUTION: {best_dist_name.upper()}\n")
        f.write("="*70 + "\n")
        f.write(f"Parameters: {get_distribution_info(best_dist_name, best_dist_info, use_unicode=False)}\n")
        f.write(f"AIC: {best_dist_info['aic']:.4f}\n")
        f.write(f"BIC: {best_dist_info['bic']:.4f}\n")
        f.write(f"Log-Likelihood: {best_dist_info['log_likelihood']:.4f}\n")
    
    print(f"  ✓ Saved: score_distribution_report.txt")


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """
    Main execution flow.
    """
    print("="*70)
    print("SCORE DISTRIBUTION ANALYZER")
    print("="*70)
    print(f"Date: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    try:
        # 1. Find metalogs folder
        metalogs_path = find_metalogs_folder()
        
        # 2. Load score data
        scores = load_score_data(metalogs_path)
        
        if len(scores) < 10:
            raise ValueError(f"Insufficient data: only {len(scores)} scores found. Need at least 10.")
        
        # 3. Fit distributions
        distributions = fit_distributions(scores)
        
        if not distributions:
            raise ValueError("Failed to fit any distributions.")
        
        # 4. Create output directory
        output_dir = os.path.join(os.path.dirname(metalogs_path), 'results')
        os.makedirs(output_dir, exist_ok=True)
        
        # 5. Generate plots
        plot_distributions(scores, distributions, output_dir)
        
        # 5b. Generate comparison plot
        plot_distribution_comparison(scores, distributions, output_dir)
        
        # 6. Save report
        save_distribution_report(scores, distributions, output_dir)
        
        # 7. Print summary
        print("\n" + "="*70)
        print("SUMMARY")
        print("="*70)
        print(f"✓ Analyzed {len(scores):,} scores")
        print(f"✓ Fitted {len(distributions)} distributions")
        
        best_dist_name = min(distributions.items(), key=lambda x: x[1]['aic'])[0]
        best_dist_info = distributions[best_dist_name]
        print(f"\n🏆 Best Fitting Distribution: {best_dist_name.upper()}")
        print(f"   Parameters: {get_distribution_info(best_dist_name, best_dist_info)}")
        print(f"   AIC: {best_dist_info['aic']:.2f}")
        print(f"   BIC: {best_dist_info['bic']:.2f}")
        
        print(f"\n✓ Results saved to: {output_dir}")
        print("="*70)
        print("COMPLETE!")
        print("="*70)
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
