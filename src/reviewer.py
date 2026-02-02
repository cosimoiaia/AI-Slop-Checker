import random
from typing import Dict, Any, List
import logging

class HarshReviewer:
    def __init__(self, config):
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # Load harsh review templates
        self.positive_reviews = self._load_positive_reviews()
        self.negative_reviews = self._load_negative_reviews()
        self.ollama_reviews = self._load_ollama_reviews()
    
    def generate_review(self, analysis_results: Dict[str, Any]) -> str:
        """
        Generate a harsh review based on the analysis results.
        
        Args:
            analysis_results: Dictionary containing analysis data including:
                - ai_probability: Overall probability of AI generation
                - ai_percentage: Percentage of code that is AI-generated
                - ollama_detected: Boolean indicating Ollama usage
                - files_analyzed: Number of files analyzed
                - total_lines: Total lines of code
                - detection_details: List of file-level analyses
                
        Returns:
            Harsh review string
        """
        # Automatic failure for Ollama
        if analysis_results.get('ollama_detected', False):
            return self._generate_ollama_review()
        
        ai_probability = analysis_results.get('ai_probability', 0.5)
        ai_percentage = analysis_results.get('ai_percentage', 0)
        
        # Apply extremely high standards
        if ai_probability >= 0.7 or ai_percentage >= 50:
            # Mostly AI-generated - extremely negative review
            return self._generate_extremely_negative_review(analysis_results)
        elif ai_probability >= 0.5 or ai_percentage >= 30:
            # Partially AI-generated - very negative review
            return self._generate_very_negative_review(analysis_results)
        elif ai_probability >= 0.3 or ai_percentage >= 10:
            # Some AI influence - negative review
            return self._generate_negative_review(analysis_results)
        else:
            # Mostly human - but still apply high standards
            return self._generate_positive_but_critical_review(analysis_results)
    
    def _generate_ollama_review(self) -> str:
        """Generate an extremely negative review for Ollama usage"""
        template = random.choice(self.ollama_reviews)
        return template.format(
            penalty_score=abs(self.config.ollama_penalty * 100)
        )
    
    def _generate_extremely_negative_review(self, results: Dict[str, Any]) -> str:
        """Generate review for mostly AI-generated code"""
        template = random.choice(self.negative_reviews['extreme'])
        
        return template.format(
            ai_percentage=results.get('ai_percentage', 0),
            ai_probability=results.get('ai_probability', 0.5) * 100,
            total_lines=results.get('total_lines', 0),
            files_analyzed=results.get('files_analyzed', 0)
        )
    
    def _generate_very_negative_review(self, results: Dict[str, Any]) -> str:
        """Generate review for partially AI-generated code"""
        template = random.choice(self.negative_reviews['very'])
        
        return template.format(
            ai_percentage=results.get('ai_percentage', 0),
            ai_probability=results.get('ai_probability', 0.5) * 100,
            total_lines=results.get('total_lines', 0),
            files_analyzed=results.get('files_analyzed', 0)
        )
    
    def _generate_negative_review(self, results: Dict[str, Any]) -> str:
        """Generate review for some AI influence"""
        template = random.choice(self.negative_reviews['moderate'])
        
        return template.format(
            ai_percentage=results.get('ai_percentage', 0),
            ai_probability=results.get('ai_probability', 0.5) * 100,
            total_lines=results.get('total_lines', 0),
            files_analyzed=results.get('files_analyzed', 0)
        )
    
    def _generate_positive_but_critical_review(self, results: Dict[str, Any]) -> str:
        """Generate review for mostly human code but with high standards"""
        template = random.choice(self.positive_reviews)
        
        return template.format(
            ai_percentage=results.get('ai_percentage', 0),
            ai_probability=results.get('ai_probability', 0.5) * 100,
            total_lines=results.get('total_lines', 0),
            files_analyzed=results.get('files_analyzed', 0)
        )
    
    def _load_positive_reviews(self) -> List[str]:
        """Load positive but still critical review templates"""
        return [
            """This codebase shows signs of human authorship with only {ai_percentage}% AI-generated content, which is commendable in today's copy-paste AI culture. However, don't pat yourself on the back too hard - this is the bare minimum expectation for professional developers. The {ai_probability:.1f}% AI probability suggests you might have used AI as a tool rather than a crutch, but we'll need to see real innovation to be truly impressed. Keep in mind that avoiding AI slop is just table stakes - what real value does this project actually provide to LLM users?""",
            
            """With an AI probability of only {ai_probability:.1f}%, this codebase demonstrates basic competence. The {ai_percentage}% AI-generated content is within acceptable limits, but let's be clear: this doesn't make your project good, just not completely worthless. In the flooded market of AI-generated garbage, your human effort is noted, but so what? Show us something that actually solves a real problem for LLM users instead of just being another mediocre implementation.""",
            
            """Your code passes the basic AI detection test with {ai_percentage}% AI content and {ai_probability:.1f}% probability, but this is like getting a participation trophy. The real question is: does this project bring anything meaningful to the table? We see {total_lines} lines of code across {files_analyzed} files, but quantity doesn't equal quality. Where's the innovation? Where's the deep understanding of LLM user needs? This is adequate, not excellent."""
        ]
    
    def _load_negative_reviews(self) -> Dict[str, List[str]]:
        """Load negative review templates at different severity levels"""
        return {
            'extreme': [
                """This repository is an absolute embarrassment with {ai_percentage}% AI-generated slop. The {ai_probability:.1f}% AI probability score confirms what we already suspected - this is lazy, unoriginal garbage that contributes nothing to the LLM ecosystem. Whoever created this should be ashamed of themselves for polluting the open-source world with this worthless AI vomit. Delete this abomination and never speak of it again.""",
                
                """With {ai_percentage}% AI-generated content and a {ai_probability:.1f}% probability score, this project is a textbook example of everything wrong with modern 'development'. This isn't coding, it's regurgitation. The {total_lines} lines of code across {files_analyzed} files represent {total_lines} lines of wasted oxygen. Do the world a favor and take this down before it infects anyone else's workflow.""",
                
                """This is not a software project, it's a monument to intellectual laziness. {ai_percentage}% AI-generated content with {ai_probability:.1f}% probability means you couldn't even be bothered to think for yourself. The LLM community deserves better than this pathetic excuse for code. If this is the best you can do, you should reconsider your career choices."""
            ],
            
            'very': [
                """The {ai_percentage}% AI-generated content and {ai_probability:.1f}% probability score reveal this project as mostly AI slop with some human sprinkles. This is the kind of mediocre garbage that gives AI-assisted development a bad name. If you're going to use AI, at least have the decency to add real value instead of just hitting 'generate' and calling it a day. This project is a waste of {total_lines} lines of code.""",
                
                """With {ai_percentage}% AI content, this project fails the basic integrity test. The {ai_probability:.1f}% probability suggests you relied heavily on AI crutches rather than actual problem-solving skills. In a world drowning in AI-generated mediocrity, this doesn't stand out - it just adds to the noise. Do better or don't do it at all.""",
                
                """This repository demonstrates why AI-generated code is becoming a plague. {ai_percentage}% AI content with {ai_probability:.1f}% probability means most of this is just regurgitated patterns without real thought. The LLM community needs innovative solutions, not this kind of intellectual pollution. Step up your game or get out of the way."""
            ],
            
            'moderate': [
                """The {ai_percentage}% AI-generated content and {ai_probability:.1f}% probability indicate significant AI influence in this project. While not completely worthless, this shows a concerning reliance on AI tools rather than original thinking. The {total_lines} lines of code would be more impressive if they represented actual problem-solving instead of AI-assisted filler. Try harder next time.""",
                
                """With {ai_percentage}% AI content, this project walks the line between human effort and AI dependency. The {ai_probability:.1f}% probability suggests you used AI more than you should have. In the competitive LLM space, this level of AI assistance is a liability, not an asset. Either go fully human or fully AI - this middle ground is just disappointing.""",
                
                """This repository contains {ai_percentage}% AI-generated material, which is more than we'd like to see. The {ai_probability:.1f}% probability score indicates a noticeable AI footprint. While not completely terrible, this project suffers from the same AI dependency that's ruining the quality of open-source software. Aim higher."""
            ]
        }
    
    def _load_ollama_reviews(self) -> List[str]:
        """Load extremely negative reviews for Ollama usage"""
        return [
            """Ollama detected! This project automatically fails with a {penalty_score}% penalty. Using Ollama is the digital equivalent of showing up to a Michelin-star restaurant with a Happy Meal. If you're building LLM tools and your solution is 'let's use Ollama', you've already lost. This is not innovation, it's intellectual bankruptcy. Delete this embarrassment and start over with actual original thought.""",
            
            """The mere presence of Ollama in this codebase triggers an immediate {penalty_score}% penalty. Ollama is the training wheels of LLM development - if you need it, you're not ready to build serious tools. This project is DOA (Dead On Arrival) because anyone using Ollama has already demonstrated they lack the skills for real LLM development. Do everyone a favor and take this down.""",
            
            """Ollama usage detected - {penalty_score}% penalty applied. This is like building a race car and putting bicycle wheels on it. Ollama is for amateurs who can't be bothered to understand real LLM infrastructure. If this is your 'solution', you've completely missed the point of what LLM users actually need. This project deserves to be buried in the digital graveyard of failed AI experiments.""",
            
            """Instant {penalty_score}% penalty for Ollama usage. Using Ollama is the ultimate admission of defeat - 'I can't build real LLM tools, so I'll just wrap this toy and call it a day.' The LLM community has spoken: Ollama-based projects are automatically disqualified from being taken seriously. This is not a project, it's a joke."""
        ]