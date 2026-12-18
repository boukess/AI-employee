import unittest
from playwright.sync_api import sync_playwright
import screening

class ScreeningTests(unittest.TestCase):
    prefs=dict(pronouns="They/Them",gender="Female",veteran=False,authorized_us=True,
               requires_sponsorship=False,screening_examples={"Preferred time zone?":"Eastern"})

    def test_boundaries(self):
        for q in ["Gender","Veteran status","Pronouns","Are you authorized to work in Canada?",
                  "Do you require sponsorship or relocation?", "I agree", "What is your salary?"]:
            self.assertFalse(screening.answer(q,self.prefs))
        self.assertFalse(screening.answer("Veteran status",{},True))
        self.assertEqual(screening.answer("Will you now or in the future require visa sponsorship for employment visa status (e.g. H-1B visa status)?",self.prefs),["No"])
        self.assertEqual(screening.answer("Are you legally authorized to work in the U.S.?",self.prefs),["Yes"])

    def test_sample(self):
        with sync_playwright() as w:
            browser=w.chromium.launch(channel="chrome",headless=True)
            page=browser.new_page()
            page.set_content("""
            <label>Pronouns*<input id=p></label>
            <label>Gender<select required id=g><option value="">Choose</option><option>Female</option></select></label>
            <label>Gender<input id=optional></label>
            <fieldset><legend>Veteran Status*</legend><label><input type=radio name=v>Yes</label>
            <label><input id=no type=radio name=v>No</label></fieldset>
            <label>Are you authorized to work in the United States?<input id=a></label>
            <label>Do you need sponsorship?<input id=s></label>
            <label>Preferred time zone?<textarea id=t></textarea></label>
            <label>Preferred time zone?<input id=prior value="Existing"></label>
            <label>Unknown<input id=u></label>""")
            self.assertEqual(screening.fill(page,self.prefs,lambda:None),6)
            self.assertTrue(page.locator("#no").is_checked())
            for k,v in dict(p="They/Them",g="Female",optional="",a="Yes",s="No",t="Eastern",prior="Existing",u="").items():
                self.assertEqual(page.locator("#"+k).input_value(),v)
            browser.close()
