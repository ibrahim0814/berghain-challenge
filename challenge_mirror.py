import random
import csv
from typing import List, Dict, Tuple

# Mirror version of challenge.py for testing strategies with synthetic data

class SyntheticPerson:
    def __init__(self, person_index: int, is_young: bool, is_well_dressed: bool):
        self.person_index = person_index
        self.is_young = is_young
        self.is_well_dressed = is_well_dressed
        self.attributes = {
            'young': is_young,
            'well_dressed': is_well_dressed
        }

class BerghainSimulator:
    def __init__(self, total_people: int = 21000, young_freq: float = 0.3, well_dressed_freq: float = 0.2):
        self.total_people = total_people
        self.young_freq = young_freq
        self.well_dressed_freq = well_dressed_freq
        self.people = self.generate_synthetic_people()
        self.constraints = [
            {'attribute': 'young', 'minCount': 600},  # 600 out of 1000 admitted
            {'attribute': 'well_dressed', 'minCount': 600}  # 600 out of 1000 admitted
        ]
        self.max_admitted = 1000  # Game stops when we admit 1000 people
        
    def generate_synthetic_people(self) -> List[SyntheticPerson]:
        """Generate synthetic people with random attributes"""
        people = []
        for i in range(self.total_people):
            # Randomly assign attributes based on frequencies
            is_young = random.random() < self.young_freq
            is_well_dressed = random.random() < self.well_dressed_freq
            people.append(SyntheticPerson(i, is_young, is_well_dressed))
        return people
    
    def run_simulation(self, strategy_func, log_filename: str = None):
        """Run simulation with given strategy - stops when 1000 people are admitted"""
        admitted_count = 0
        rejected_count = 0
        young_count = 0
        well_dressed_count = 0
        
        # Track rejections milestone
        milestone_1000_mentioned = False
        
        log_data = []
        
        # Debug: Count total available people with each attribute
        total_young = sum(1 for p in self.people if p.is_young)
        total_well_dressed = sum(1 for p in self.people if p.is_well_dressed)
        total_both = sum(1 for p in self.people if p.is_young and p.is_well_dressed)
        total_either = sum(1 for p in self.people if p.is_young or p.is_well_dressed)
        
        print(f"🎮 Starting simulation with {self.total_people} people generated")
        print(f"📊 Available: {total_young} young, {total_well_dressed} well-dressed, {total_both} both, {total_either} either")
        print(f"📋 Constraints: young >= {self.constraints[0]['minCount']}, well_dressed >= {self.constraints[1]['minCount']}")
        print(f"🎯 Goal: Admit exactly {self.max_admitted} people with minimum requirements met")
        
        for i in range(len(self.people)):
            # Stop if we've admitted 1000 people
            if admitted_count >= self.max_admitted:
                print(f"🛑 Stopping simulation - admitted {self.max_admitted} people at person #{i}")
                break
            person = self.people[i]
            
            # Use strategy to decide
            should_accept = strategy_func(
                person.attributes, 
                self.constraints, 
                admitted_count, 
                rejected_count, 
                young_count, 
                well_dressed_count
            )
            
            # Update counts
            if should_accept:
                admitted_count += 1
                if person.is_young:
                    young_count += 1
                if person.is_well_dressed:
                    well_dressed_count += 1
            else:
                rejected_count += 1
                
                # Check for 1000 rejections milestone
                if rejected_count == 1000 and not milestone_1000_mentioned:
                    print(f"🚨 MILESTONE: Reached 1000 rejections at person #{i}")
                    milestone_1000_mentioned = True
            
            # Log data
            # Debug: Check if we're admitting people with no attributes
            if should_accept and not person.is_young and not person.is_well_dressed:
                print(f"🚨 ERROR: Admitted person #{i} with NO attributes! This should never happen!")
            
            log_entry = {
                'person_index': i,
                'is_young': person.is_young,
                'is_well_dressed': person.is_well_dressed,
                'decision': should_accept,
                'admitted_count': admitted_count,
                'rejected_count': rejected_count,
                'young_count': young_count,
                'well_dressed_count': well_dressed_count
            }
            log_data.append(log_entry)
            
            # Progress output (every 100 people)
            if (i + 1) % 100 == 0:
                young_icon = "Y" if person.is_young else "-"
                dressed_icon = "D" if person.is_well_dressed else "-"
                decision = "ACCEPT" if should_accept else "REJECT"
                
                young_progress = f"{young_count}/{self.constraints[0]['minCount']}"
                dressed_progress = f"{well_dressed_count}/{self.constraints[1]['minCount']}"
                
                print(f"Person #{i:4d}: [{young_icon}{dressed_icon}] {decision:6s} | Y:{young_progress:8s} D:{dressed_progress:8s} | Admitted:{admitted_count:4d} Rejected:{rejected_count:4d}")
        
        # Save log if filename provided
        if log_filename:
            self.save_log(log_data, log_filename)
            
        # Final results
        young_req = self.constraints[0]['minCount']
        dressed_req = self.constraints[1]['minCount']
        
        # Debug: Count breakdown of admitted people
        admitted_both = sum(1 for entry in log_data if entry['decision'] and entry['is_young'] and entry['is_well_dressed'])
        admitted_only_young = sum(1 for entry in log_data if entry['decision'] and entry['is_young'] and not entry['is_well_dressed'])
        admitted_only_dressed = sum(1 for entry in log_data if entry['decision'] and not entry['is_young'] and entry['is_well_dressed'])
        admitted_neither = sum(1 for entry in log_data if entry['decision'] and not entry['is_young'] and not entry['is_well_dressed'])
        
        print(f"\n📊 SIMULATION RESULTS:")
        print(f"   Total processed: {len(log_data)}")
        print(f"   Admitted: {admitted_count}/{self.max_admitted}")
        print(f"   Rejected: {rejected_count}")
        print(f"   🔍 Admitted breakdown: {admitted_both} both, {admitted_only_young} only-young, {admitted_only_dressed} only-dressed, {admitted_neither} neither")
        print(f"   Young admitted: {young_count}/{young_req} ({'✓' if young_count >= young_req else '❌'})")
        print(f"   Well-dressed admitted: {well_dressed_count}/{dressed_req} ({'✓' if well_dressed_count >= dressed_req else '❌'})")
        
        success = (admitted_count == self.max_admitted and 
                  young_count >= young_req and 
                  well_dressed_count >= dressed_req)
        print(f"   Result: {'🎉 SUCCESS' if success else '❌ FAILED'}")
        
        if admitted_count < self.max_admitted:
            print(f"   ⚠️  Warning: Only admitted {admitted_count} people, needed {self.max_admitted}")
        
        if admitted_neither > 0:
            print(f"   🚨 ERROR: Admitted {admitted_neither} people with NO attributes!")
        
        return {
            'success': success,
            'admitted': admitted_count,
            'rejected': rejected_count,
            'young_count': young_count,
            'well_dressed_count': well_dressed_count,
            'log_data': log_data
        }
    
    def save_log(self, log_data: List[Dict], filename: str):
        """Save simulation log to CSV file"""
        with open(filename, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['person_index', 'is_young', 'is_well_dressed', 'decision'])
            for entry in log_data:
                writer.writerow([
                    entry['person_index'],
                    entry['is_young'],
                    entry['is_well_dressed'],
                    entry['decision']
                ])
        print(f"📝 Log saved to {filename}")

# ORIGINAL STRATEGY (from main challenge.py file)
def should_accept_person_original(attributes, constraints, admitted_count, rejected_count, young_count, well_dressed_count):
    """
    ORIGINAL Simple strategy:
    - Accept if young OR well_dressed until BOTH minimums are met
    - Once both minimums are met, accept everyone
    """
    is_young = attributes.get('young', False)
    is_well_dressed = attributes.get('well_dressed', False)

    # Get constraint requirements
    young_required = 0
    well_dressed_required = 0

    for constraint in constraints:
        if constraint['attribute'] == 'young':
            young_required = constraint['minCount']
        elif constraint['attribute'] == 'well_dressed':
            well_dressed_required = constraint['minCount']

    # If we've already met BOTH requirements, accept everyone
    if young_count >= young_required and well_dressed_count >= well_dressed_required:
        return True

    # Otherwise accept if they have either attribute
    return is_young or is_well_dressed

# NEW STRATEGY - Minimize rejections
def should_accept_person_new(attributes, constraints, admitted_count, rejected_count, young_count, well_dressed_count):
    """
    NEW Strategy - Minimize rejections:
    - NEVER reject anyone with young OR well_dressed attributes
    - Only reject people with neither attribute
    - Goal: 0 rejections of qualified people
    """
    is_young = attributes.get('young', False)
    is_well_dressed = attributes.get('well_dressed', False)

    # Always accept anyone with either attribute - never reject qualified people!
    if is_young or is_well_dressed:
        return True

    if 1000 - admitted_count > 650:
        return is_young and is_well_dressed
    
    # Only reject people with neither attribute
    return False

def compare_strategies():
    """Compare original vs new strategy using the same synthetic data"""
    print("🔬 STRATEGY COMPARISON")
    print("=" * 60)
    
    # Create simulator with 21k people - using frequencies from real data
    simulator = BerghainSimulator(total_people=21000, young_freq=0.322, well_dressed_freq=0.322)
    
    print(f"📊 Generated {len(simulator.people)} people with same random seed for fair comparison")
    
    print("\n1️⃣ TESTING ORIGINAL STRATEGY")
    print("-" * 40)
    original_results = simulator.run_simulation(
        should_accept_person_original, 
        log_filename="synthetic_log_original.txt"
    )
    
    print("\n2️⃣ TESTING NEW STRATEGY")
    print("-" * 40)
    # Use the same people data for fair comparison
    new_results = simulator.run_simulation(
        should_accept_person_new, 
        log_filename="synthetic_log_new.txt"
    )
    
    print("\n📈 COMPARISON SUMMARY")
    print("=" * 50)
    print(f"{'Metric':<20} {'Original':<15} {'New':<15}")
    print("-" * 50)
    
    # Game result comparison
    original_status = "SUCCESS" if original_results['success'] else "FAILED"
    new_status = "SUCCESS" if new_results['success'] else "FAILED"
    print(f"{'Game Result':<20} {original_status:<15} {new_status:<15}")
    
    # Admitted comparison
    print(f"{'Admitted':<20} {original_results['admitted']:<15} {new_results['admitted']:<15}")
    
    # Rejected comparison
    print(f"{'Rejected':<20} {original_results['rejected']:<15} {new_results['rejected']:<15}")
    
    # Young count comparison
    print(f"{'Young Count':<20} {original_results['young_count']:<15} {new_results['young_count']:<15}")
    
    # Well-dressed comparison
    print(f"{'Well-dressed':<20} {original_results['well_dressed_count']:<15} {new_results['well_dressed_count']:<15}")
    
    return original_results, new_results

if __name__ == "__main__":
    # No fixed seed - new random data each run
    # But both strategies will use the same data within each run for fair comparison
    compare_strategies()
