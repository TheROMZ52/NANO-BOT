-- Backfill the existing Persian C++ preference into the account-wide safe profile.
update public.nano_memories
set visibility = 'shared'
where platform = 'rubika'
  and memory ~* 'سی‌پلاس‌پلاس'
  and memory !~* '(رمز|پسورد|password|token|secret|شماره تلفن|آدرس خانه|کد ملی|اطلاعات بانکی|بیماری|دارو|مذهب|دین|گرایش سیاسی|گرایش جنسی)';
